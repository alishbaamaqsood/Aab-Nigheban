import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.interpolation import (newton_forward, lagrange, forward_differences, choose_window,
                                   interpolate_at, make_level_function, holdout_test, simulator_test)
from backend.root_finding import find_crossing_times
from backend.main import app


# ---------------------------------------------------------------- methods
def test_both_methods_exact_for_cubic():
    x = [0, 1, 2, 3]
    y = [v**3 for v in x]
    assert newton_forward(x, y, 1.5) == pytest.approx(3.375)
    assert lagrange(x, y, 1.5) == pytest.approx(3.375)


def test_reproduce_known_points_and_arrays():
    x, y = [10, 15, 20, 25], [3.0, 7.0, 4.0, 9.0]
    assert np.allclose(newton_forward(x, y, x), y)
    assert np.allclose(lagrange(x, y, x), y)


def test_forward_difference_table():
    assert forward_differences([1, 8, 27, 64]) == [[1, 8, 27, 64], [7, 19, 37], [12, 18], [6]]


def test_lagrange_unequal_spacing_newton_needs_equal():
    x, y = [0, 1, 3], [1, 2, 10]          # y = x^2 + 1
    assert lagrange(x, y, 2) == pytest.approx(5.0)
    with pytest.raises(ValueError):
        newton_forward(x, y, 2)


def test_bad_points():
    with pytest.raises(ValueError):
        lagrange([0, 0, 1], [1, 2, 3], 0.5)
    with pytest.raises(ValueError):
        lagrange([0], [1], 0.5)
    with pytest.raises(ValueError):
        newton_forward([0, 1], [1, 2, 3], 0.5)


# ---------------------------------------------------------------- windows / data
def test_choose_window():
    t = np.arange(0, 50, 5.0)
    assert choose_window(t, 12.5, 4, "forward") == slice(2, 6)
    assert choose_window(t, 12.5, 4, "centered") == slice(1, 5)
    assert choose_window(t, 47, 4, "forward") == slice(6, 10)       # shifted inward at the end


def test_same_points_same_answer():
    t = np.arange(0, 60, 5.0)
    y = np.sin(t / 10)
    for x in (7.5, 21, 33.3):
        a = interpolate_at(t, y, x, "newton_forward", 4, "centered")
        b = interpolate_at(t, y, x, "lagrange", 4, "centered")
        assert a == pytest.approx(b, abs=1e-12)


def test_level_function_respects_gaps_and_root_finding():
    t = [0, 5, 10, 15, 100, 105, 110, 115]
    y = [10, 20, 30, 40, 0, 0, 0, 0]
    f = make_level_function(t, y, "lagrange", 4)
    assert f(7.5) == pytest.approx(25.0)          # linear data stays linear, not pulled by the gap
    cs = find_crossing_times(t[:4], y[:4], 22.0, level_fn=f)
    assert cs[0]["newton_raphson"]["root"] == pytest.approx(6.0, abs=1e-6)


def test_holdout_and_simulator_errors():
    t = np.arange(0, 600, 5.0)
    y = 0.5 * t + 3                                # straight line: no error
    r = holdout_test(t, y, 3, "newton_forward", 4)
    assert r["count"] > 0 and r["max"] < 1e-9
    assert simulator_test("lagrange", 8)["mae"] < simulator_test("lagrange", 4)["mae"]


# ---------------------------------------------------------------- API
client = TestClient(app)


def test_api_interpolate():
    body = client.post("/interpolate", json={"x_points": [0, 1, 2, 3], "y_points": [0, 1, 8, 27],
                                             "x": [1.5, 2.5]}).json()
    assert body["newton_forward"] == pytest.approx([3.375, 15.625])
    assert body["lagrange"] == pytest.approx([3.375, 15.625])
    assert body["difference_table"][-1] == [6.0]
    bad = client.post("/interpolate", json={"x_points": [0, 1, 3], "y_points": [0, 1, 9], "x": [2],
                                            "method": "newton_forward"})
    assert bad.status_code == 400


def test_api_level_at(tmp_path, monkeypatch):
    import backend.routes_backend1 as r
    csv = tmp_path / "tank1_clean.csv"
    csv.write_text("time,level,timestamp\n" + "\n".join(
        f"{t},{t / 5},2018-02-14 00:00:00" for t in range(0, 100, 5)))
    monkeypatch.setattr(r, "DATA_FILE", str(csv))
    r._data.cache_clear()
    try:
        ok = client.get("/interpolate/level?at=2018-02-14 00:12:30").json()
        assert ok["level_cm"] == pytest.approx(2.5)
        assert client.get("/interpolate/level?at=500").status_code == 404
        assert client.get("/interpolate/level?at=tomorrow").status_code == 400
    finally:
        r._data.cache_clear()
