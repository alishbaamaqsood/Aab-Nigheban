import math

import pytest

from backend.simulator import DEFAULT_MODEL as M, simulate
from backend.root_finding import (ivt_check, bisection, newton_raphson, find_brackets,
                                  find_crossing_times, format_time)

f = lambda x: x**2 - 2


def test_ivt():
    assert ivt_check(f, 0, 2)["has_root"]
    assert not ivt_check(f, 2, 3)["has_root"]


def test_bisection_and_newton():
    b = bisection(f, 0, 2, tol=1e-8)
    n = newton_raphson(f, 1.0, df=lambda x: 2 * x, tol=1e-10)
    assert b.converged and b.root == pytest.approx(math.sqrt(2), abs=1e-7)
    assert n.converged and n.root == pytest.approx(math.sqrt(2), abs=1e-10)
    assert n.iterations < b.iterations


def test_bisection_fails_without_sign_change():
    r = bisection(f, 2, 3)
    assert not r.converged and r.root is None


def test_newton_numerical_derivative():
    assert newton_raphson(f, 1.0, tol=1e-10).root == pytest.approx(math.sqrt(2), abs=1e-8)


def test_find_brackets_directions():
    br = find_brackets([0, 1, 2, 3], [-1, 1, 2, -2])
    assert [(a, b, d) for a, b, d in br] == [(0, 1, "rising"), (2, 3, "falling")]


def test_find_brackets_steps_over_readings_equal_to_target():
    # plateau exactly at the target: one crossing spanning the plateau
    assert find_brackets([0, 1, 2, 3], [1, 0, 0, -1]) == [(0.0, 3.0, "falling")]
    # level only touches the target and goes back: not a crossing
    assert find_brackets([0, 1, 2], [1, 0, 1]) == []


def test_newton_stops_when_it_lands_on_a_root():
    r = newton_raphson(lambda x: 0.0 if 1 <= x <= 2 else x - 1.5, 1.5)
    assert r.converged and r.root == 1.5 and r.iterations == 0


def test_crossings_on_sampled_data():
    d = simulate(1440, 5)
    cs = find_crossing_times(d["time"], d["level"], M.full_level, tol=1e-8)
    exact = M.exact_crossing_times(M.full_level)
    assert [c["direction"] for c in cs] == ["rising", "falling"]
    for c, e in zip(cs, exact):
        # piecewise-linear curve: within a fraction of a minute of the truth
        assert c["bisection"]["root"] == pytest.approx(e, abs=0.5)
        assert c["newton_raphson"]["root"] == pytest.approx(c["bisection"]["root"], abs=1e-6)


def test_format_time():
    assert format_time(553.4) == "09:13"
    assert format_time(60, start_hour=23) == "00:00"
