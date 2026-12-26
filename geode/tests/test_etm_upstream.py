"""Regression fixtures for the December 2026 selective ETM ports."""

import os
import sys
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from com import PlotETM
from geode.etm.core import s_score
from geode.etm.core.data_classes import ModelingParameters
from geode.etm.core.type_declarations import JumpType
from geode.etm.stacker import stacker
from geode.etm.stacker.types import ConstraintType
from geode.etm.visualization.field_plot import FieldVisualizer
from geode.pyDate import Date


@pytest.mark.parametrize(
    ("co", "post", "kind"),
    [
        (np.array([1]), np.array([1]), JumpType.COSEISMIC_JUMP_DECAY),
        (np.array([0]), np.array([1]), JumpType.POSTSEISMIC_ONLY),
        (0.0, 0.0, None),
    ],
)
def test_single_station_score_cache(monkeypatch, co, post, kind):
    date = datetime(2020, 1, 2)
    event = dict(
        id="test",
        location="fixture",
        lat=1.0,
        lon=2.0,
        depth=10,
        mag=7.2,
        date=date,
        strike1=np.nan,
        coseismic=None,
        hash=None,
    )
    cnn = Mock()
    cnn.query_float.return_value = [event]
    factory = Mock()
    factory.return_value.score.return_value = co, post
    monkeypatch.setattr(s_score, "Score", factory)
    start = Date(datetime=date)

    def load():
        result = s_score.ScoreTable(cnn, "net", "test", 1, 3, start, start + 1, 6)
        return [e.jump_type for e in result.table]

    expected = [kind] if kind is not None else []
    assert load() == expected
    cached = cnn.insert.call_args.kwargs
    assert type(cached["coseismic"]) is float
    assert type(cached["postseismic"]) is float
    event.update(cached)
    assert load() == expected
    factory.assert_called_once()
    cnn.insert.assert_called_once()


def test_invalid_score_shape_keeps_old_cache_entry(monkeypatch):
    cnn = Mock()
    cnn.query_float.return_value = [
        dict(
            id="test",
            location="fixture",
            lat=1.0,
            lon=2.0,
            depth=10,
            mag=7.2,
            date=datetime(2020, 1, 2),
            strike1=np.nan,
            coseismic=0,
            hash=-1,
        )
    ]
    factory = Mock()
    factory.return_value.score.return_value = np.array([1, 0]), 0
    monkeypatch.setattr(s_score, "Score", factory)
    start = Date(year=2020, doy=1)
    with pytest.raises(ValueError, match="size 1"):
        s_score.ScoreTable(cnn, "net", "test", 1, 3, start, start + 1, 6)
    cnn.delete.assert_not_called()
    cnn.insert.assert_not_called()


@pytest.mark.parametrize(
    ("source", "options", "expected"),
    [
        ("net.test", [], 3650),
        ("net.test", ["-post_back", "library"], 1825),
        ("net.test", ["-post_back", "0"], 0),
        ("net.test", ["-post_back", "2016/01/01"], Date(year=2016, doy=1)),
        ("stations.kml", [], 3650),
        ("stations.kmz", ["-post_back", "5"], 1825),
    ],
)
def test_plotetm_window_before_database_access(monkeypatch, source, options, expected):
    assert ModelingParameters().post_seismic_back_lim == 1825
    monkeypatch.setattr(sys, "argv", ["PlotETM", source, *options])
    resolve = PlotETM.postseismic_lookback

    class Resolved(Exception):
        pass

    def capture(value):
        assert resolve(value) == expected
        raise Resolved

    monkeypatch.setattr(PlotETM, "postseismic_lookback", capture)
    monkeypatch.setattr(PlotETM.dbConnection, "Cnn", Mock(side_effect=AssertionError))
    with pytest.raises(Resolved):
        PlotETM.main()


@pytest.mark.parametrize(
    ("lookback", "start"),
    [(0, 59000), (1825, 57175), (Date(mjd=58000), 58000), (Date(mjd=59001), 59000)],
)
def test_kml_window_includes_observations_and_requested_history(
    monkeypatch, tmp_path, lookback, start
):
    kml = tmp_path / "test.kml"
    kml.write_text(
        '<kml xmlns="http://www.opengis.net/kml/2.2"><Placemark><name>net.test</name>'
        "<Point><coordinates>10,20,0</coordinates></Point></Placemark></kml>"
    )
    series = tmp_path / "test.txt"
    series.write_text("59002 1 2 3\n59000 4 5 6\n")
    table = Mock(return_value=SimpleNamespace(table=[]))
    monkeypatch.setattr(PlotETM, "ScoreTable", table)
    monkeypatch.setattr(PlotETM, "get_country_code", lambda *args: "USA")
    PlotETM.read_kml_or_kmz(
        Mock(), str(kml), None, 6, str(series), ("mjd", "x", "y", "z"), lookback
    )
    assert table.call_args.kwargs["sdate"].mjd == start
    assert table.call_args.kwargs["edate"].mjd == 59002


def test_stacker_folder_auto_names_station_plots(tmp_path, monkeypatch):
    from com.EtmStacker import EtmStackerShell

    monkeypatch.chdir(tmp_path)
    engine = Mock(solved=True, stations=[dict(network_code="net", station_code="test")])
    engine.command_history = []
    shell = EtmStackerShell(engine, None)
    shell.do_plot_etm("net.test plots")
    assert (tmp_path / "plots").is_dir()
    engine.plot_constrained_etm.assert_called_once_with(0, "plots" + os.sep)


@pytest.mark.parametrize(
    "kind", [ConstraintType.INTERSEISMIC, ConstraintType.POSTSEISMIC]
)
def test_field_plot_preserves_station_identity(monkeypatch, kind):
    engine = stacker.EtmStacker()
    engine.stations = [
        SimpleNamespace(network_code=net, station_code="test", lat=1, lon=2)
        for net in ("one", "two", "tri")
    ]
    field = SimpleNamespace(
        description="fixture",
        get_interpolation_grid_geographic=lambda: (None, None),
        base_type=kind,
        event=SimpleNamespace(id="event"),
        relaxation=engine.config.relaxation.max(),
        constrain_stations=[engine.stations[2], engine.stations[0]],
        constrained_parameters=np.array([[3, 1], [6, 2], [9, 3]]),
        enu_field=np.zeros((3, 2)),
    )
    engine.fields = [field]
    plot = Mock()
    monkeypatch.setattr(stacker, "plot_velocity_field", plot)
    engine.plot_grid_result()
    expected = np.array([[1, 0, 3], [2, 0, 6], [3, 0, 9]])
    factor = np.log10(2) if kind == ConstraintType.POSTSEISMIC else 1
    np.testing.assert_allclose(plot.call_args.args[5][0], expected * factor)


def test_uncertainty_ellipses_skip_missing_and_clip_negative_variance():
    view = FieldVisualizer()
    grid = np.ones((1, 9))
    state = view.state
    state.xi_grid = state.yi_grid = state.ve_grid = state.vn_grid = grid
    state.cov_grid = grid.copy()
    state.cov_grid[0, ::4] = [2, np.nan, 0]
    state.reference_vector = 1
    axis = Mock()
    with np.errstate(invalid="raise"):
        view._draw_ellipses(axis, 0, 1)
    assert axis.add_patch.call_count == 2
    first, last = [call.args[0] for call in axis.add_patch.call_args_list]
    assert first.height == 0 < first.width
    assert last.width == last.height > 0
    assert state.cov_grid[0, 0] == 2
