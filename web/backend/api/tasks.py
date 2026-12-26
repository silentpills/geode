"""Single-owner station gap updates for the web application's local Redis."""

import logging
from uuid import uuid4

from celery import shared_task
from django.conf import settings
from redis import Redis, RedisError

from . import utils

logger = logging.getLogger("django")

# Keep the legacy Django key occupied until an older lease expires. Its value
# is opaque bytes. Never deserialize it or adopt it on behalf of an old job.
LOCK_KEY = ":1:update_gaps_status_lock"
QUEUE_SECONDS = 120
RUN_SECONDS = 3600

# A delivery must exchange its reservation for a *different* owner token.
# This prevents both duplicate delivery and late publisher cleanup from
# interfering with the worker. Check and mutate in the same Redis command.
_REPLACE_OWNER = """
if redis.call('get', KEYS[1]) ~= ARGV[1] then return 0 end
redis.call('set', KEYS[1], ARGV[2], 'EX', ARGV[3])
return 1
"""
_RELEASE_OWNER = """
if redis.call('get', KEYS[1]) ~= ARGV[1] then return 0 end
return redis.call('del', KEYS[1])
"""


def _redis():
    return Redis.from_url(
        settings.CELERY_BROKER_URL, socket_connect_timeout=3, socket_timeout=3
    )


def _release(client, token):
    try:
        client.eval(_RELEASE_OWNER, 1, LOCK_KEY, token)
    except RedisError:
        # Do not mask the task or publisher exception. The TTL bounds recovery.
        logger.warning("Could not release the gap update lease. Awaiting expiry.")


def enqueue_gap_update():
    """Reserve the manual request before sending it to Celery."""
    token = uuid4().hex
    with _redis() as client:
        if not client.set(LOCK_KEY, token, nx=True, ex=QUEUE_SECONDS):
            return False
        try:
            update_gaps_status.delay(token)
        except Exception:
            _release(client, token)
            raise
    return True


def _run_gap_update(reservation=None):
    owner = uuid4().hex
    with _redis() as client:
        if reservation is None:
            acquired = client.set(LOCK_KEY, owner, nx=True, ex=RUN_SECONDS)
        else:
            acquired = client.eval(
                _REPLACE_OWNER, 1, LOCK_KEY, reservation, owner, RUN_SECONDS
            )
        if not acquired:
            return

        def confirm_lease():
            # Run inside the station transaction. Losing a lease while processing
            # even a single slow station must abort its writes before commit.
            if not client.eval(_REPLACE_OWNER, 1, LOCK_KEY, owner, owner, RUN_SECONDS):
                raise RuntimeError("Lost the station gap update lease")

        try:
            utils.StationMetaUtils.update_gaps_status_for_all_station_meta_needed(
                confirm_lease=confirm_lease
            )
        finally:
            _release(client, owner)


@shared_task
def update_gaps_status(reservation=None):
    """Ignore pre-upgrade deliveries without a reservation. Beat retries pending rows."""
    if reservation:
        _run_gap_update(reservation)


@shared_task
def update_gaps_status_periodic():
    _run_gap_update()
