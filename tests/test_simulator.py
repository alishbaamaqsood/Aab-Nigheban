import pytest

from backend.simulator import DEFAULT_MODEL as M, simulate


def test_simulator_volume_is_integral_of_flow():
    # dV/dt from central difference must equal net_flow
    t, h = 300.0, 1e-4
    dv = (M.volume(t + h) - M.volume(t - h)) / (2 * h)
    assert dv == pytest.approx(float(M.net_flow(t)), rel=1e-6)
    assert float(M.volume(0)) == M.v0


def test_simulate_format():
    d = simulate(1440, 5)
    assert len(d["time"]) == 289 and d["time"][1] - d["time"][0] == 5
    assert max(d["percent"]) <= 100


def test_exact_crossings_are_roots():
    times = M.exact_crossing_times(M.full_level)
    assert len(times) == 2
    for t in times:
        assert float(M.volume(t)) == pytest.approx(M.full_level, abs=1e-9)
