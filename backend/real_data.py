"""
Real-data analysis  (Back End II - Alishba)

Runs integration + root finding on cleaned Tank 1 readings:
  * daily average water level (Trapezoidal vs Simpson's 1/3)
  * every time the tank became FULL (level rising past full_level) and
    LOW (level falling past low_level), found by Bisection and
    Newton-Raphson on the 5-minute data, compared with the raw sensor
    reading (~every 40 s) that actually crossed the threshold.

Input (agreed team format), CSV columns:
    time       minutes since a fixed start; 5-min steps, long gaps left empty
    level      water level, cm
    timestamp  optional clock time of each row (used to print real dates)

Run:
    python -m backend.real_data data/tank1_clean.csv --raw data/tank1_raw.csv \
        --full 60 --low 15 --out docs/real_data_results.txt
"""

import argparse
import csv
from datetime import datetime, timedelta

import numpy as np

from .integration import trapezoidal, simpson_13_any
from .root_finding import find_crossing_times, format_time


# ---------------------------------------------------------------- loading
def load_cleaned_csv(path: str, time_col: str = "time", level_col: str = "level") -> tuple[list, list]:
    """Read a cleaned CSV into two plain lists (rows with empty level are skipped)."""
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


def read_start_time(path: str) -> datetime | None:
    """Clock time of time = 0, from the first row's `timestamp` column (if any)."""
    with open(path, newline="", encoding="utf-8") as fh:
        row = next(csv.DictReader(fh), None)
    if not row or not row.get("timestamp"):
        return None
    return datetime.fromisoformat(row["timestamp"]) - timedelta(minutes=float(row["time"]))


def clock(t0: datetime | None, minutes: float | None) -> str | None:
    if minutes is None:
        return None
    if t0 is None:
        return format_time(minutes)
    return (t0 + timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- helpers
def split_segments(time, level, step: float | None = None) -> list[tuple[np.ndarray, np.ndarray]]:
    """Split readings wherever a gap is bigger than one step (methods need equal spacing)."""
    t = np.asarray(time, dtype=float)
    y = np.asarray(level, dtype=float)
    if len(t) < 2:
        return [(t, y)] if len(t) else []
    d = np.diff(t)
    step = step or float(np.median(d))
    cuts = np.where(d > 1.5 * step)[0] + 1
    return [(ts, ys) for ts, ys in zip(np.split(t, cuts), np.split(y, cuts)) if len(ts) >= 2]


def observed_crossing(time, level, target: float, start: float, end: float,
                      direction: str = "rising") -> float | None:
    """First actual reading in [start, end] that reached the target in this direction."""
    for ti, yi in zip(np.asarray(time, float), np.asarray(level, float)):
        if start <= ti <= end + 1e-9 and (yi >= target if direction == "rising" else yi <= target):
            return float(ti)
    return None


def daily_averages(time, level, t0: datetime | None = None, min_coverage: float = 0.9) -> list[dict]:
    """
    Average level for each calendar day (or each 1440-min block if no t0):
    integral of level dt / covered time, using both rules on every continuous piece.
    Days with less than `min_coverage` of the day covered are skipped.
    """
    t = np.asarray(time, float)
    y = np.asarray(level, float)
    offset = (t0.hour * 60 + t0.minute + t0.second / 60) if t0 else 0.0
    day_idx = np.floor((t + offset) / 1440).astype(int)
    rows = []
    for d in np.unique(day_idx):
        m = day_idx == d
        trap_sum = simp_sum = span = 0.0
        for ts, ys in split_segments(t[m], y[m]):
            s = ts[-1] - ts[0]
            trap_sum += trapezoidal(ys, x=ts)
            simp_sum += simpson_13_any(ys, x=ts)[0]
            span += s
        if span < min_coverage * 1440 - 10:
            continue
        start = d * 1440 - offset
        rows.append({
            "day": (t0 + timedelta(minutes=start)).strftime("%Y-%m-%d") if t0 else int(d),
            "hours_covered": span / 60,
            "trapezoidal": trap_sum / span,
            "simpson13": simp_sum / span,
            "difference": abs(trap_sum - simp_sum) / span,
        })
    return rows


# ---------------------------------------------------------------- events
def _events(segments, target, direction, tol, raw, t0, debounce, level_fn):
    events, last = [], -np.inf
    for ts, ys in segments:
        for c in find_crossing_times(ts, ys, target, "both", tol, level_fn=level_fn):
            if c["direction"] != direction:
                continue
            a, b = c["bracket"]
            if a - last < debounce:          # sensor jitter: same refill/drain counted once (6 h)
                continue
            last = b
            step = b - a
            if raw is not None:
                actual = observed_crossing(raw[0], raw[1], target, a - step / 2, b + step / 2, direction)
            else:
                actual = observed_crossing(ts, ys, target, a, b, direction)
            ev = {"bracket": [a, b], "ivt_ok": c["ivt"]["has_root"],
                  "actual_reading_min": actual, "actual_clock": clock(t0, actual)}
            for m in ("bisection", "newton_raphson"):
                r = c[m]
                ev[m] = {
                    "time_min": r["root"], "iterations": r["iterations"], "converged": r["converged"],
                    "clock": clock(t0, r["root"]),
                    "diff_from_reading_min": None if (r["root"] is None or actual is None) else actual - r["root"],
                }
            events.append(ev)
    return events


def analyse(time, level, full_level: float, low_level: float | None = None, tol: float = 1e-6,
            raw: tuple[list, list] | None = None, t0: datetime | None = None,
            debounce_min: float = 360.0, level_fn=None) -> dict:
    """
    Full Back End II analysis on real readings.
    raw:       optional (time, level) of the un-averaged sensor readings, used as the
               "actual" crossing time. Without it the 5-min readings are used.
    level_fn:  optional continuous curve (e.g. Fiza's interpolation); default is
               piecewise-linear between readings.
    """
    segments = split_segments(time, level)
    total_span = sum(ts[-1] - ts[0] for ts, _ in segments)
    result = {
        "segments": len(segments),
        "hours_covered": total_span / 60,
        "average_level": {
            "trapezoidal": sum(trapezoidal(ys, x=ts) for ts, ys in segments) / total_span,
            "simpson13": sum(simpson_13_any(ys, x=ts)[0] for ts, ys in segments) / total_span,
        },
        "full_level": full_level,
        "fill_events": _events(segments, full_level, "rising", tol, raw, t0, debounce_min, level_fn),
    }
    if low_level is not None:
        result["low_level"] = low_level
        result["low_events"] = _events(segments, low_level, "falling", tol, raw, t0, debounce_min, level_fn)
    return result


# ---------------------------------------------------------------- report
def report(result: dict, daily: list[dict]) -> str:
    out = []
    p = out.append
    p("REAL DATA - Mendeley Tank 1 (Back End II)")
    p(f"Continuous segments: {result['segments']}, hours covered: {result['hours_covered']:.1f}")
    a = result["average_level"]
    p(f"Overall average level: Trapezoidal {a['trapezoidal']:.4f} cm | Simpson's 1/3 {a['simpson13']:.4f} cm")

    p("\nTABLE R1 - Daily average water level (cm)")
    p(f"{'day':<12} {'hours':>6} | {'Trapezoidal':>12} {'Simpson 1/3':>12} {'|diff|':>10}")
    for r in daily:
        p(f"{str(r['day']):<12} {r['hours_covered']:>6.1f} | {r['trapezoidal']:>12.4f} {r['simpson13']:>12.4f} "
          f"{r['difference']:>10.2e}")

    for key, title, lvl in (("fill_events", "TANK FULL (level rising past", "full_level"),
                            ("low_events", "TANK LOW (level falling past", "low_level")):
        if key not in result:
            continue
        evs = result[key]
        p(f"\nTABLE R{2 if key == 'fill_events' else 3} - {title} {result[lvl]} cm): {len(evs)} events")
        p(f"{'actual (raw reading)':<20} | {'Bisection':<19} {'it':>3} {'diff(min)':>9} | "
          f"{'Newton-Raphson':<19} {'it':>3} {'diff(min)':>9}")
        for e in evs:
            b, n = e["bisection"], e["newton_raphson"]
            dfmt = lambda v: "-" if v is None else f"{v:9.2f}"
            p(f"{str(e['actual_clock']):<20} | {str(b['clock']):<19} {b['iterations']:>3} {dfmt(b['diff_from_reading_min']):>9} | "
              f"{str(n['clock']):<19} {n['iterations']:>3} {dfmt(n['diff_from_reading_min']):>9}")
        diffs = [abs(e["bisection"]["diff_from_reading_min"]) for e in evs
                 if e["bisection"]["diff_from_reading_min"] is not None]
        if diffs:
            p(f"mean |predicted - actual| = {np.mean(diffs):.2f} min, max = {np.max(diffs):.2f} min")
    p("\ndiff = actual raw reading time - predicted time (minutes).")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Back End II analysis on cleaned Tank 1 data")
    ap.add_argument("csv", help="cleaned 5-min CSV (time,level[,timestamp])")
    ap.add_argument("--raw", help="raw readings CSV (time,level) for actual crossing times")
    ap.add_argument("--full", type=float, required=True, help="full threshold, cm")
    ap.add_argument("--low", type=float, help="low threshold, cm")
    ap.add_argument("--out", help="save the report to this file")
    ap.add_argument("--interp", choices=["newton_forward", "lagrange"],
                    help="use an interpolated level curve (4 points) instead of straight lines")
    args = ap.parse_args(argv)

    t, y = load_cleaned_csv(args.csv)
    t0 = read_start_time(args.csv)
    raw = load_cleaned_csv(args.raw) if args.raw else None
    level_fn = None
    if args.interp:
        from .interpolation import make_level_function
        level_fn = make_level_function(t, y, args.interp, 4)
    result = analyse(t, y, args.full, args.low, raw=raw, t0=t0, level_fn=level_fn)
    text = report(result, daily_averages(t, y, t0))
    if args.interp:
        text = f"Level curve between readings: {args.interp} (4 points)\n" + text
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")


if __name__ == "__main__":
    main()
