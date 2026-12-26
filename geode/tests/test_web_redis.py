"""Web broker contracts. Use a disposable Redis URL for the integration cases."""

import json
import os
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from celery.beat import Scheduler, Service
from kombu.exceptions import OperationalError
from redis import Redis, RedisError

django = pytest.importorskip("django", reason="Use the Pixi web environment")
BACKEND = Path(__file__).resolve().parents[2] / "web" / "backend"


@pytest.fixture
def web(monkeypatch):
    monkeypatch.syspath_prepend(str(BACKEND))
    monkeypatch.setenv("DJANGO_SETTINGS_MODULE", "config.settings")
    monkeypatch.setenv("DJANGO_SECRET_KEY", "local-web-test-fixture")
    monkeypatch.setenv("POSTGRES_HOST", "invalid.invalid")
    monkeypatch.setenv("REDIS_PASSWORD", "")
    django.setup()
    from api import tasks, views
    from config.celery import app

    publish = Mock()
    refresh = Mock()
    refresh_all = (
        tasks.utils.StationMetaUtils.update_gaps_status_for_all_station_meta_needed
    )
    monkeypatch.setattr(tasks.update_gaps_status, "delay", publish)
    monkeypatch.setattr(
        tasks.utils.StationMetaUtils,
        "update_gaps_status_for_all_station_meta_needed",
        refresh,
    )
    return SimpleNamespace(
        app=app,
        submit=views.UpdateGapsStatus().post,
        retire=views.DeleteUpdateGapsStatusBlock().post,
        tasks=tasks,
        publish=publish,
        refresh=refresh,
        refresh_all=refresh_all,
    )


def test_beat_builds_static_schedule_in_memory(web, tmp_path):
    config = web.app.conf
    assert config.accept_content == config.result_accept_content == ["json"]
    assert config.task_serializer == config.result_serializer == "json"
    assert config.event_serializer == "json"
    assert config.beat_scheduler == "celery.beat:Scheduler"
    assert "--schedule=" not in (BACKEND / "supervisord.conf").read_text()
    service = Service(
        web.app,
        scheduler_cls=config.beat_scheduler,
        schedule_filename=str(tmp_path / "schedule"),
    )
    with closing(service.get_scheduler()) as scheduler:
        assert type(scheduler) is Scheduler
        entry = scheduler.schedule["update-gaps-status"]
        assert entry.task == "api.tasks.update_gaps_status_periodic"
        assert entry.schedule.run_every.total_seconds() == 10
        assert entry.options["expires"] == 10
    assert not list(tmp_path.iterdir())


def test_unavailable_lock_and_retired_unlock(web, monkeypatch):
    unavailable = Mock(side_effect=RedisError("offline"))
    monkeypatch.setattr(web.tasks, "_redis", unavailable)
    assert web.retire(None).status_code == 410
    web.tasks.update_gaps_status.run()  # Old queued job without a reservation.
    unavailable.assert_not_called()
    assert web.submit(None).status_code == 503
    web.publish.assert_not_called()
    web.refresh.assert_not_called()


@pytest.fixture
def broker(web, monkeypatch):
    from django.conf import settings
    from django.test import override_settings

    url = os.getenv("GEODE_TEST_REDIS_URL")
    if not url:
        pytest.skip("Set GEODE_TEST_REDIS_URL to a disposable Redis database")
    # Only touch unique keys, even when several test workers share a server.
    key = f"geode-test-{uuid4().hex}"
    monkeypatch.setattr(web.tasks, "LOCK_KEY", key)
    cache = {**settings.CACHES["default"], "LOCATION": url}
    with (
        override_settings(CELERY_BROKER_URL=url, CACHES={"default": cache}),
        Redis.from_url(url) as client,
    ):
        try:
            yield client
        finally:
            client.delete(key)


def test_cache_exchanges_only_json(web, broker):
    from django.core.cache import cache

    key = web.tasks.LOCK_KEY + "-cache"
    raw = cache.make_key(key)
    assert raw != f":1:{key}"
    value = {"valid": True, "ids": [1, 2], "name": "estación"}
    try:
        cache.set(key, value, timeout=30)
        assert json.loads(broker.get(raw)) == cache.get(key) == value
        broker.set(raw, b"not-json", ex=30)
        with pytest.raises(json.JSONDecodeError):
            cache.get(key)
        with pytest.raises(TypeError):
            cache.set(key, object(), timeout=30)
    finally:
        broker.delete(raw)


def test_manual_handoff_rejects_duplicate_and_periodic_runs(web, broker):
    key = web.tasks.LOCK_KEY
    assert web.submit(None).status_code == 201
    token = web.publish.call_args.args[0]
    assert 0 < broker.ttl(key) <= web.tasks.QUEUE_SECONDS
    assert web.submit(None).status_code == 429
    web.tasks.update_gaps_status_periodic.run()
    web.refresh.assert_not_called()

    def overlap(**kwargs):
        assert broker.get(key) != token.encode()
        assert web.tasks.QUEUE_SECONDS < broker.ttl(key) <= web.tasks.RUN_SECONDS
        assert web.retire(None).status_code == 410
        assert web.submit(None).status_code == 429
        web.tasks.update_gaps_status.run(token)
        web.tasks.update_gaps_status_periodic.run()
        web.tasks._release(broker, token)  # Publisher timed out after delivery.
        assert broker.exists(key)

    web.refresh.side_effect = overlap
    web.tasks.update_gaps_status.run(token)
    web.tasks.update_gaps_status.run(token)
    web.refresh.assert_called_once()
    web.publish.assert_called_once()
    assert not broker.exists(key)


def test_late_delivery_and_late_publisher_cannot_take_successor(web, broker):
    key = web.tasks.LOCK_KEY
    web.publish.side_effect = OperationalError("offline")
    assert web.submit(None).status_code == 503
    assert not broker.exists(key)
    stale = web.publish.call_args.args[0]
    web.publish.side_effect = None
    assert web.submit(None).status_code == 201
    successor = broker.get(key)
    web.tasks.update_gaps_status.run(stale)
    web.tasks._release(broker, stale)
    web.refresh.assert_not_called()
    assert broker.get(key) == successor


@pytest.mark.parametrize("manual", [False, True])
def test_task_exception_releases_its_own_lease(web, broker, manual):
    key = web.tasks.LOCK_KEY
    web.refresh.side_effect = ValueError("station failed")
    task = web.tasks.update_gaps_status_periodic
    args = ()
    if manual:
        assert web.submit(None).status_code == 201
        task = web.tasks.update_gaps_status
        args = web.publish.call_args.args
    with pytest.raises(ValueError, match="station failed"):
        task.run(*args)
    assert not broker.exists(key)


def test_legacy_lock_blocks_both_paths_without_decoding(web, broker):
    key = web.tasks.LOCK_KEY
    broker.set(key, b"opaque bytes", ex=20)
    assert web.submit(None).status_code == 429
    web.tasks.update_gaps_status_periodic.run()
    web.tasks.update_gaps_status.run()
    assert web.retire(None).status_code == 410
    web.refresh.assert_not_called()
    assert broker.get(key) == b"opaque bytes"


def test_lease_loss_rolls_back_only_unfinished_station(
    web, broker, monkeypatch, postgres_connection
):
    from django.db import connection

    # Run the real per-station transaction against the private test cluster.
    connection.close()
    info = postgres_connection.info
    for name, value in {
        "HOST": info.host,
        "PORT": str(info.port),
        "USER": info.user,
        "NAME": info.dbname,
        "PASSWORD": "",
    }.items():
        monkeypatch.setitem(connection.settings_dict, name, value)

    key = web.tasks.LOCK_KEY
    station_meta = web.tasks.utils.models.StationMeta
    records = Mock()
    records.exclude.return_value = [1, 2, 3]
    monkeypatch.setattr(station_meta.objects, "filter", Mock(return_value=records))
    web.refresh.side_effect = web.refresh_all
    processed = []

    def update(station):
        processed.append(station)
        assert connection.in_atomic_block
        with connection.cursor() as cursor:
            cursor.execute("INSERT INTO processed VALUES (%s)", [station])
        if station == 1:
            assert web.submit(None).status_code == 429
            broker.expire(key, 10)
        elif station == 2:
            assert broker.ttl(key) > 10  # First station renewed its lease.
            broker.set(key, "successor", ex=60)

    monkeypatch.setattr(web.tasks.utils.StationMetaUtils, "update_gaps_status", update)
    try:
        with connection.cursor() as cursor:
            cursor.execute("CREATE TEMP TABLE processed (station integer)")
        with pytest.raises(RuntimeError, match="Lost the station gap update lease"):
            web.tasks.update_gaps_status_periodic.run()
        assert processed == [1, 2]
        assert broker.get(key) == b"successor"
        with connection.cursor() as cursor:
            cursor.execute("SELECT station FROM processed")
            assert cursor.fetchall() == [(1,)]
    finally:
        connection.close()
