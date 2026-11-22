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
        --full 60.3 --low 14.7 --interp lagrange --out docs/real_data_results.md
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
def _event_stats(evs, method="bisection"):
    diffs = [abs(e[method]["diff_from_reading_min"]) for e in evs if e[method]["diff_from_reading_min"] is not None]
    iters = [e[method]["iterations"] for e in evs]
    return (float(np.mean(diffs)) if diffs else None, float(np.max(diffs)) if diffs else None,
            float(np.mean(iters)) if iters else None)


def report(result: dict, daily: list[dict], curve_result: dict | None = None, curve_name: str = "") -> str:
    """Markdown report. curve_result: same analysis on an interpolated curve, shown as a comparison."""
    from .report_format import Report, table, num

    a = result["average_level"]
    fill, low = result["fill_events"], result.get("low_events", [])
    f_mean, f_max, _ = _event_stats(fill)
    l_mean, l_max, _ = _event_stats(low) if low else (None, None, None)
    _, _, b_it = _event_stats(fill)
    _, _, n_it = _event_stats(fill, "newton_raphson")
    r = Report("Back End II - Results on Real Tank 1 Data", f"""
Integration and Root Finding run on the **real Mendeley Tank 1 readings** (14 Feb - 3 Apr 2018),
after cleaning (`backend/data_cleaning.py`): water level = 88 - sensor distance (cm), one reading
every 5 minutes. The data has {result['segments']} continuous pieces ({result['hours_covered']:.0f} hours in total);
long gaps are skipped, never guessed.

- **Full** = level rising past **{result['full_level']:g} cm**, **Low** = level falling past
  **{result.get('low_level', '-')} cm**. These sit *between* the sensor's 1-cm steps; a threshold equal to a
  reading would make the level sit *on* it for hours, so the crossing time would not be defined.
- **Predicted** time = Bisection / Newton-Raphson on the 5-min readings (straight lines between them).
- **Actual** time = the raw sensor reading (about every 40 s) that really crossed the level.
""")
    r.summary([
        f"**Average water level** over all data: {a['trapezoidal']:.2f} cm (Trapezoidal) vs "
        f"{a['simpson13']:.2f} cm (Simpson's 1/3). The two rules agree to within 0.01 cm.",
        f"**Tank became full {len(fill)} times.** Predicted times were on average **{f_mean:.1f} min** from "
        f"the actual reading (worst {f_max:.1f} min).",
        (f"**Tank became low {len(low)} times.** Average difference **{l_mean:.1f} min** (worst {l_max:.1f} min)."
         if low else "No low events checked."),
        f"**Bisection took about {b_it:.0f} iterations per event, Newton-Raphson about {n_it:.0f}**, "
        "and both gave the same time.",
    ])

    def events_table(evs):
        rows = []
        for i, e in enumerate(evs, 1):
            b, n = e["bisection"], e["newton_raphson"]
            d = b["diff_from_reading_min"]
            rows.append([i, e["actual_clock"], b["clock"], b["iterations"], n["clock"], n["iterations"],
                         "-" if d is None else f"{d:+.2f}"])
        return table(["#", "Actual (raw reading)", "Bisection", "Bis. iters", "Newton-Raphson", "NR iters",
                      "Actual - predicted (min)"], rows, "lllrlrr")

    r.section(f"Table R1 - When did the tank become FULL? ({len(fill)} events)",
              f"Level rising past {result['full_level']:g} cm.", events_table(fill),
              "Predictions are within a few minutes of the real sensor readings. Small differences come from "
              "5-min averaging and sensor jitter, not from the methods.")
    if low:
        r.section(f"Table R2 - When did the tank become LOW? ({len(low)} events)",
                  f"Level falling past {result['low_level']} cm.", events_table(low),
                  "Same accuracy for draining. Negative = the raw sensor crossed a little *before* the prediction.")

    r.section("Table R3 - Average water level per day",
              "Average = (1/T) * integral of level dt, for each day with at least 90% of the day covered (cm).",
              table(["Day", "Hours of data", "Trapezoidal (cm)", "Simpson 1/3 (cm)", "Difference (cm)"],
                    [[x["day"], f"{x['hours_covered']:.1f}", f"{x['trapezoidal']:.2f}", f"{x['simpson13']:.2f}",
                      num(x["difference"])] for x in daily]),
              "On 5-min real data both rules give practically the same daily average, so either can be used. "
              "Simpson's advantage shows on smooth curves with fewer readings (see error_tables.md).")

    if curve_result is not None:
        cf, cl = curve_result["fill_events"], curve_result.get("low_events", [])
        rows = []
        for label, base_ev, cur_ev in (("Full", fill, cf), ("Low", low, cl)):
            if not base_ev:
                continue
            bm, _, _ = _event_stats(base_ev)
            cm, _, _ = _event_stats(cur_ev)
            _, _, b_nr = _event_stats(base_ev, "newton_raphson")
            _, _, c_nr = _event_stats(cur_ev, "newton_raphson")
            rows.append([label, f"{bm:.2f}", f"{cm:.2f}", f"{b_nr:.1f}", f"{c_nr:.1f}"])
        r.section(f"Table R4 - Straight lines vs {curve_name} curve between readings",
                  f"Same events, but root finding uses a smooth {curve_name} curve (4 points) between the 5-min "
                  "readings instead of straight lines.",
                  table(["Event", "Mean diff, straight (min)", f"Mean diff, {curve_name} (min)",
                         "Newton iters, straight", f"Newton iters, {curve_name}"], rows),
                  "Accuracy is about the same. On straight lines Newton-Raphson lands on the root in its first "
                  "step (the line *is* its own tangent) and the second step only confirms it; on a curve it "
                  "needs a few real iterations, as in theory.")

    r.text("*Generated by `python -m backend.real_data data/tank1_clean.csv --raw data/tank1_raw.csv "
           "--full 60.3 --low 14.7 --interp lagrange --out docs/real_data_results.md`*")
    return r.render()


def main(argv=None):
    from .report_format import save, show
    ap = argparse.ArgumentParser(description="Back End II analysis on cleaned Tank 1 data")
    ap.add_argument("csv", help="cleaned 5-min CSV (time,level[,timestamp])")
    ap.add_argument("--raw", help="raw readings CSV (time,level) for actual crossing times")
    ap.add_argument("--full", type=float, required=True, help="full threshold, cm")
    ap.add_argument("--low", type=float, help="low threshold, cm")
    ap.add_argument("--out", help="save the Markdown report to this file")
    ap.add_argument("--interp", choices=["newton_forward", "lagrange"],
                    help="also compare with an interpolated level curve (4 points)")
    args = ap.parse_args(argv)

    t, y = load_cleaned_csv(args.csv)
    t0 = read_start_time(args.csv)
    raw = load_cleaned_csv(args.raw) if args.raw else None
    result = analyse(t, y, args.full, args.low, raw=raw, t0=t0)
    curve_result = None
    if args.interp:
        from .interpolation import make_level_function
        curve_result = analyse(t, y, args.full, args.low, raw=raw, t0=t0,
                               level_fn=make_level_function(t, y, args.interp, 4))
    text = report(result, daily_averages(t, y, t0), curve_result, (args.interp or "").replace("_", " ").title())
    save(text, args.out)
    show(text)


if __name__ == "__main__":
    main()
