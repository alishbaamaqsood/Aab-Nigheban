from datetime import datetime

import numpy as np
import pytest

from backend.real_data import (analyse, load_cleaned_csv, read_start_time, split_segments,
                               daily_averages, observed_crossing)


def test_real_data_pipeline(tmp_path):
    t = np.arange(0, 600, 5.0)
    level = 20 + 0.12 * t                     # stand-in readings in cm
    csv_path = tmp_path / "clean.csv"
    csv_path.write_text("time,level\n" + "\n".join(f"{a},{b}" for a, b in zip(t, level)))
    tt, yy = load_cleaned_csv(str(csv_path))
    out = analyse(tt, yy, full_level=80.0)
    ev = out["fill_events"][0]
    assert ev["ivt_ok"]
    assert ev["bisection"]["time_min"] == pytest.approx(500.0, abs=1e-5)
    assert ev["actual_reading_min"] == pytest.approx(500.0)


def test_gaps_are_split_and_skipped(tmp_path):
    csv_path = tmp_path / "clean.csv"
    csv_path.write_text("time,level,timestamp\n2.5,10,2018-02-14 04:52:30\n7.5,11,2018-02-14 04:57:30\n"
                        "12.5,,2018-02-14 05:02:30\n17.5,13,2018-02-14 05:07:30\n22.5,14,2018-02-14 05:12:30\n")
    t, y = load_cleaned_csv(str(csv_path))
    assert t == [2.5, 7.5, 17.5, 22.5]
    assert [len(s[0]) for s in split_segments(t, y)] == [2, 2]
    assert read_start_time(str(csv_path)) == datetime(2018, 2, 14, 4, 50)


def test_fill_and_low_events_with_raw_and_debounce():
    # level: rises past 60 at t=100, small dip back below and up again (jitter),
    # then drains past 15 much later
    t = np.arange(0, 2000, 5.0)
    y = np.interp(t, [0, 200, 205, 210, 1000, 1990], [40, 80, 59, 80, 70, 10])
    raw_t = np.arange(0, 2000, 0.5)
    raw_y = np.interp(raw_t, t, y)
    out = analyse(t, y, 60.0, 15.0, raw=(raw_t, raw_y))
    assert len(out["fill_events"]) == 1                  # jitter at t~205 ignored (6 h debounce)
    ev = out["fill_events"][0]
    assert ev["bisection"]["time_min"] == pytest.approx(100.0, abs=1e-4)
    assert ev["newton_raphson"]["time_min"] == pytest.approx(100.0, abs=1e-4)
    assert ev["actual_reading_min"] == pytest.approx(100.0)
    assert len(out["low_events"]) == 1 and out["low_events"][0]["bisection"]["time_min"] > 1800


def test_observed_crossing_direction():
    assert observed_crossing([0, 1, 2], [20, 14, 10], 15, 0, 2, "falling") == 1.0
    assert observed_crossing([0, 1, 2], [20, 14, 10], 15, 0, 2, "rising") == 0.0


def test_daily_averages_both_rules_agree_on_linear_data():
    t = np.arange(2.5, 2 * 1440, 5.0)
    rows = daily_averages(t, 0.01 * t)
    assert len(rows) == 2
    for r in rows:
        assert r["trapezoidal"] == pytest.approx(r["simpson13"], abs=1e-9)
