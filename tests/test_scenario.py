import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.scenario import Scenario, PumpWindow, UsagePeak, run, estimate_level, find_events, error_table
from backend.real_data import flow_rates, daily_flows
from backend.main import app


def simple(initial, rate_in, rate_out, capacity=1000.0):
    pumps = [PumpWindow(0, 1440, rate_in)] if rate_in else []
    return Scenario(capacity=capacity, initial=initial, pumps=pumps, base_use=rate_out, peaks=[])


# ---------------------------------------------------------------- exact integrals
def test_exact_integrals_match_fine_numerical_integration():
    sc = Scenario()
    t = np.linspace(0, 2 * 1440, 400001)
    assert sc.total_out(2 * 1440) == pytest.approx(np.trapezoid(sc.outflow(t), t), rel=1e-6)
    assert sc.total_in(1440) == pytest.approx(25 * 60 + 12 * 30)
    assert sc.total_in(1440 + 360) == pytest.approx(25 * 60 + 12 * 30 + 25 * 30)     # next day, pump half way


# ---------------------------------------------------------------- hand-checkable events
def test_overflow_time_by_hand():
    # 300 L, +40 in, -15 out -> +25 L/min -> 700 L more needed -> 28 min
    r = run(simple(300, 40, 15))
    ov = r["events"][0]
    assert ov["type"] == "overflow" and ov["time_min"] == pytest.approx(28.0, abs=1e-5)
    assert ov["newton_raphson"]["time_min"] == pytest.approx(28.0, abs=1e-6)
    assert ov["ivt"]["has_root"]
    assert ov["spilled_L"] == pytest.approx(25 * (1440 - 28), rel=1e-6)          # spills all day


def test_empty_time_by_hand():
    r = run(simple(500, 0, 2))
    assert [(e["type"], round(e["time_min"], 4)) for e in r["events"]] == [("empty", 250.0)]
    assert r["events"][0]["unmet_demand_L"] == pytest.approx(2 * (1440 - 250), rel=1e-6)


def test_empty_then_refill_then_empty_again():
    # 100 L, uses 1 L/min -> empty at 100; pump 600-700 at 5 L/min (net +4) -> dry until 600,
    # 400 L at 700, then 1 L/min -> empty again at 1100
    sc = Scenario(capacity=1000, initial=100, pumps=[PumpWindow(600, 700, 5)], base_use=1, peaks=[])
    ev = run(sc)["events"]
    assert [(e["type"], round(e["time_min"], 4)) for e in ev] == [("empty", 100.0), ("empty", 1100.0)]
    assert ev[0]["ends_min"] == pytest.approx(600, abs=1e-5)
    assert ev[0]["unmet_demand_L"] == pytest.approx(500, abs=1e-3)


def test_default_scenario_events_and_no_false_overflow():
    ev = run(Scenario())["events"]
    assert [e["type"] for e in ev] == ["overflow", "empty"]
    assert ev[0]["ends_min"] == pytest.approx(390, abs=1e-4)                     # spills until the pump stops
    for e in ev:
        assert e["bisection"]["time_min"] == pytest.approx(e["newton_raphson"]["time_min"], abs=1e-5)
        assert e["newton_raphson"]["iterations"] < e["bisection"]["iterations"]


# ---------------------------------------------------------------- integration
def test_level_estimates_stay_in_tank_and_simpson_is_better():
    sc = Scenario()
    for m in ("trapezoidal", "simpson13"):
        v = estimate_level(sc, 1440, 5, m)
        assert v.min() >= 0 and v.max() <= sc.capacity
    rows = error_table(sc, steps=(30, 15, 5))
    for row in rows:
        assert row["simpson13_max_error_L"] < row["trapezoidal_max_error_L"]
    assert rows[-1]["trapezoidal_max_error_L"] < rows[0]["trapezoidal_max_error_L"]


def test_validation():
    with pytest.raises(ValueError):
        Scenario(initial=2000)
    with pytest.raises(ValueError):
        Scenario(pumps=[PumpWindow(500, 400, 5)])
    with pytest.raises(ValueError):
        Scenario(peaks=[UsagePeak(100, 2, 0)])


# ---------------------------------------------------------------- real data flows
def test_flow_rates_and_daily_flows():
    t = np.arange(0, 3 * 1440, 5.0)
    y = np.where(t < 1440, 50 - 0.01 * t, 35.6 + 0.02 * (t - 1440))    # drains on day 1, fills after
    y = np.minimum(y, 69)
    r = flow_rates(t, y)
    assert r[10] == pytest.approx(-0.01) and r[400] == pytest.approx(0.02)
    rows = daily_flows(t, y)
    assert rows[0]["outflow_cm"] == pytest.approx(14.4, abs=0.2) and rows[0]["inflow_cm"] < 0.2
    for row in rows:
        assert row["net_cm"] == pytest.approx(row["level_change_cm"], abs=0.2)


# ---------------------------------------------------------------- API
client = TestClient(app)


def test_api_scenario():
    d = client.get("/scenario/default").json()
    assert d["summary"]["first_overflow"]["clock"] == "05:59"
    assert len(d["time"]) == len(d["level_exact"]) == len(d["inflow"]) == 289
    r = client.post("/scenario", json={"initial": 300, "pumps": [{"start": 0, "end": 1440, "rate": 40}],
                                       "base_use": 15, "peaks": []}).json()
    assert r["events"][0]["time_min"] == pytest.approx(28.0, abs=1e-5)
    assert client.post("/scenario", json={"initial": 5000}).status_code == 400
    assert client.post("/scenario", json={"step": 0}).status_code == 422
    assert len(client.get("/scenario/error-table").json()) == 5
