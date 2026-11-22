import numpy as np
import pytest

from backend.simulator import DEFAULT_MODEL as M, simulate
from backend.integration import (trapezoidal, simpson_13, simpson_13_any, integrate_function,
                                 volume_change, cumulative_trapezoidal, average_level)


def test_trapezoidal_exact_for_linear():
    x = np.linspace(0, 4, 5)
    assert trapezoidal(3 * x + 1, x=x) == pytest.approx(28.0)


def test_simpson_exact_for_cubic():
    x = np.linspace(0, 2, 5)
    assert simpson_13(x**3, x=x) == pytest.approx(4.0)


def test_simpson_rejects_odd_intervals():
    with pytest.raises(ValueError):
        simpson_13([1, 2, 3, 4], h=1)
    value, used_trap = simpson_13_any([1, 2, 3, 4], h=1)
    assert used_trap and value == pytest.approx(7.5)


def test_uneven_spacing_rejected():
    with pytest.raises(ValueError):
        trapezoidal([1, 2, 3], x=[0, 1, 3])


def test_simulated_volume_change_and_simpson_more_accurate():
    exact = M.exact_volume_change(0, 720)
    trap = integrate_function(M.net_flow, 0, 720, 144, "trapezoidal")
    simp = integrate_function(M.net_flow, 0, 720, 144, "simpson13")
    assert abs(simp - exact) < abs(trap - exact) < 0.1
    d = simulate(720, 5)
    assert volume_change(d["time"], d["net_flow"], "simpson13") == pytest.approx(exact, abs=1e-3)
    cum = cumulative_trapezoidal(d["time"], d["net_flow"], M.v0)
    assert cum[-1] == pytest.approx(float(M.volume(720)), abs=0.1)


def test_average_level():
    assert average_level([0, 10, 20], [5, 5, 5]) == pytest.approx(5)
