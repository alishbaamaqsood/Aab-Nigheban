"""
Interpolation error tables  (Back End I)

Run:  python -m backend.interpolation_tables --out docs/interpolation_results.txt
      (also writes data/interpolation_tables.json, which /interpolate/error-tables serves)
"""

import argparse
import json
import os

import numpy as np

from .interpolation import (newton_forward, lagrange, forward_differences, choose_window,
                            holdout_test, simulator_test)
from .real_data import load_cleaned_csv, read_start_time, clock

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DATA_FILE = os.path.join(DATA_DIR, "tank1_clean.csv")
TABLES_JSON = os.path.join(DATA_DIR, "interpolation_tables.json")

SPACINGS = [2, 3, 6, 12]               # keep every k-th 5-min reading -> 10, 15, 30, 60 min data
POINTS = [2, 3, 4, 6, 8, 10]


def simulator_table(points=POINTS) -> list[dict]:
    """Exact curve known: error of each method vs number of points (hourly samples)."""
    return [{"n_points": n,
             "newton_forward_mae": simulator_test("newton_forward", n)["mae"],
             "lagrange_mae": simulator_test("lagrange", n)["mae"]} for n in points]


def gap_table(t, y, spacings=SPACINGS) -> list[dict]:
    """Real data: rebuild hidden 5-min readings from sparser data (4 points)."""
    rows = []
    for k in spacings:
        lin = holdout_test(t, y, k, "lagrange", 2)
        nf = holdout_test(t, y, k, "newton_forward", 4)
        lg = holdout_test(t, y, k, "lagrange", 4)
        rows.append({"data_every_min": 5 * k, "hidden": lg["count"],
                     "linear_mae": lin["mae"], "newton_forward_mae": nf["mae"], "lagrange_mae": lg["mae"],
                     "newton_forward_rmse": nf["rmse"], "lagrange_rmse": lg["rmse"]})
    return rows


def points_table(t, y, keep_every: int = 6, points=POINTS) -> list[dict]:
    """Real data (30-min spacing): error vs number of points; shows Runge's phenomenon."""
    return [{"n_points": n,
             "newton_forward_mae": holdout_test(t, y, keep_every, "newton_forward", n)["mae"],
             "lagrange_mae": holdout_test(t, y, keep_every, "lagrange", n)["mae"],
             "newton_forward_centered_mae": holdout_test(t, y, keep_every, "newton_forward", n, "centered")["mae"]}
            for n in points]


def worked_example(t, y, t0, at: float | None = None, n: int = 4) -> dict:
    """
    Hand-checkable example for the report: 4 readings around a tank refill,
    the forward difference table, and both estimates at a time between readings.
    """
    t = np.asarray(t, float)
    y = np.asarray(y, float)
    if at is None:  # first place the level climbs fast (a refill) and the 5-min steps are unbroken
        for i in range(1, len(t) - n):
            if y[i + 1] - y[i] >= 3 and np.allclose(np.diff(t[i - 1:i + n]), 5.0):
                at = float(t[i] + 2.5)
                break
    w = choose_window(t, at, n, "forward")
    xs, ys = t[w], y[w]
    return {"at_min": at, "at_clock": clock(t0, at),
            "x_points": xs.tolist(), "clocks": [clock(t0, v) for v in xs], "y_points": ys.tolist(),
            "difference_table": forward_differences(ys),
            "newton_forward": newton_forward(xs, ys, at), "lagrange": lagrange(xs, ys, at),
            "linear": float(np.interp(at, xs, ys))}


def all_tables(path: str = DATA_FILE) -> dict:
    t, y = load_cleaned_csv(path)
    t0 = read_start_time(path)
    return {"simulator": simulator_table(), "gap_size": gap_table(t, y),
            "number_of_points": points_table(t, y), "worked_example": worked_example(t, y, t0)}


def report(tables: dict) -> str:
    out = []
    p = out.append
    f = lambda v: "-" if v is None else f"{v:10.4f}"
    p("INTERPOLATION - Newton's Forward vs Lagrange")

    p("\nTABLE I1 - Simulator (exact curve), samples every 60 min, estimate every 5 min: mean |error| (L)")
    p(f"{'points':>6} | {'Newton Fwd':>12} {'Lagrange':>12}")
    for r in tables["simulator"]:
        p(f"{r['n_points']:>6} | {r['newton_forward_mae']:>12.3e} {r['lagrange_mae']:>12.3e}")
    p("  Smooth curve: more points -> much smaller error. Lagrange uses points on both sides of x,")
    p("  Newton's Forward only points to the right, so Lagrange is more accurate with the same count.")

    p("\nTABLE I2 - Real Tank 1: hide readings, rebuild them from sparser data (4 points): mean |error| (cm)")
    p(f"{'data every':>10} {'hidden':>7} | {'linear(2)':>10} {'Newton Fwd':>10} {'Lagrange':>10} | "
      f"{'NF rmse':>8} {'Lag rmse':>8}")
    for r in tables["gap_size"]:
        p(f"{str(r['data_every_min']) + ' min':>10} {r['hidden']:>7} | {f(r['linear_mae'])} {f(r['newton_forward_mae'])} "
          f"{f(r['lagrange_mae'])} | {r['newton_forward_rmse']:>8.4f} {r['lagrange_rmse']:>8.4f}")
    p("  Bigger gaps -> bigger error. Real readings move in 1-cm steps and jump at refills,")
    p("  so a straight line (2 points) is already as good as higher-degree curves.")

    p("\nTABLE I3 - Real Tank 1 (30-min data): mean |error| (cm) vs number of points")
    p(f"{'points':>6} | {'Newton Fwd':>10} {'Lagrange':>10} {'NF centred':>10}")
    for r in tables["number_of_points"]:
        p(f"{r['n_points']:>6} | {f(r['newton_forward_mae'])} {f(r['lagrange_mae'])} {f(r['newton_forward_centered_mae'])}")
    p("  Newton's Forward error grows fast with more points (Runge's phenomenon: the polynomial swings")
    p("  away from the data on the far side). Given the SAME centred points, Newton's Forward = Lagrange")
    p("  exactly, because only one polynomial passes through n points.")

    ex = tables["worked_example"]
    p(f"\nWORKED EXAMPLE - level at {ex['at_clock']} (t = {ex['at_min']} min) during a refill")
    for c, x, yv in zip(ex["clocks"], ex["x_points"], ex["y_points"]):
        p(f"  {c}   t = {x:>9.1f}   y = {yv:6.2f} cm")
    p("  Forward differences:")
    for k, row in enumerate(ex["difference_table"]):
        p(f"    D^{k}: " + "  ".join(f"{v:7.2f}" for v in row))
    p(f"  Newton's Forward = {ex['newton_forward']:.4f} cm | Lagrange = {ex['lagrange']:.4f} cm | "
      f"linear = {ex['linear']:.4f} cm")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=DATA_FILE)
    ap.add_argument("--out", help="save the text report here")
    ap.add_argument("--json", default=TABLES_JSON,
                    help="save the tables as JSON for the API (takes ~1 min, so it is done once, offline)")
    args = ap.parse_args(argv)
    tables = all_tables(args.csv)
    text = report(tables)
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    with open(args.json, "w", encoding="utf-8") as fh:
        json.dump(tables, fh, indent=1)


if __name__ == "__main__":
    main()
