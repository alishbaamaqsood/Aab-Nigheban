"""
Real-data comparison  (Back End II - Alishba)

Runs integration + root finding on Fiza's CLEANED Tank 1 data and compares
the predicted "full" time with when the tank actually became full.

Expected input (agreed team format), a CSV with columns:
    time   -> minutes since start, equally spaced (5 min)
    level  -> cm (or %)
"""

import csv

import numpy as np

from .integration import average_level
from .root_finding import find_crossing_times, format_time


def load_cleaned_csv(path: str, time_col: str = "time", level_col: str = "level") -> tuple[list, list]:
    """Read Fiza's cleaned CSV into two plain lists."""
    time, level = [], []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row.get(level_col, "") in ("", "nan", "NaN"):
                continue
            time.append(float(row[time_col]))
            level.append(float(row[level_col]))
    if not time:
        raise ValueError(f"no rows with columns '{time_col}' and '{level_col}' in {path}")
    return time, level


def observed_crossing(time, level, target: float, start: float, end: float) -> float | None:
    """First actual reading in [start, end] whose level reached the target."""
    t = np.asarray(time, dtype=float)
    y = np.asarray(level, dtype=float)
    for ti, yi in zip(t, y):
        if start <= ti <= end + 1e-9 and yi >= target:
            return float(ti)
    return None


def analyse(time, level, full_level: float, tol: float = 1e-6, start_hour: int = 0,
            level_fn=None) -> dict:
    """
    Full Back End II analysis on real readings:
      * average level (Trapezoidal & Simpson's 1/3)
      * every time the tank filled past `full_level`, by Bisection & Newton-Raphson,
        compared with the first actual reading that reached it.
    level_fn: optional continuous curve from Fiza's interpolation module.
    """
    result = {
        "average_level": {
            "trapezoidal": average_level(time, level, "trapezoidal"),
            "simpson13": average_level(time, level, "simpson13"),
        },
        "full_level": full_level,
        "fill_events": [],
    }
    for c in find_crossing_times(time, level, full_level, "both", tol, level_fn=level_fn):
        if c["direction"] != "rising":
            continue
        a, b = c["bracket"]
        actual = observed_crossing(time, level, full_level, a, b)
        event = {"bracket": [a, b], "ivt_ok": c["ivt"]["has_root"], "actual_reading_min": actual,
                 "actual_clock": None if actual is None else format_time(actual, start_hour)}
        for m in ("bisection", "newton_raphson"):
            r = c[m]
            event[m] = {
                "time_min": r["root"], "iterations": r["iterations"], "converged": r["converged"],
                "clock": None if r["root"] is None else format_time(r["root"], start_hour),
                "diff_from_reading_min": None if (r["root"] is None or actual is None) else actual - r["root"],
            }
        result["fill_events"].append(event)
    return result


if __name__ == "__main__":
    import json
    import sys

    if len(sys.argv) < 3:
        print("usage: python -m backend.real_data <cleaned.csv> <full_level>")
        sys.exit(1)
    t, y = load_cleaned_csv(sys.argv[1])
    print(json.dumps(analyse(t, y, float(sys.argv[2])), indent=2))
