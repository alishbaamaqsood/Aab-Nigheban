"""
Interpolation error tables  (Back End I)

Run:  python -m backend.interpolation_tables --out docs/interpolation_results.md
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
    from .report_format import Report, table, num

    sim, gap, pts, ex = tables["simulator"], tables["gap_size"], tables["number_of_points"], tables["worked_example"]
    g10 = next(r for r in gap if r["data_every_min"] == 10)
    g60 = next(r for r in gap if r["data_every_min"] == 60)
    p4 = next(r for r in pts if r["n_points"] == 4)
    p10 = next(r for r in pts if r["n_points"] == max(x["n_points"] for x in pts))

    r = Report("Interpolation - Newton's Forward vs Lagrange", """
**Interpolation** estimates the tank level *between* two readings (for example at 09:25:00 when
readings exist only at 09:22:30 and 09:27:30) and rebuilds missing readings.

- **Newton's Forward** needs equally spaced readings. It builds a forward-difference table and uses
  the reading just *left* of x plus the next ones to the right.
- **Lagrange** works with any spacing. We use the readings *centred* around x (2 left, 2 right).
- Through the same n points there is only **one** polynomial, so both methods give the same answer on
  the same points. They differ in how it is computed and which points are natural for each.

**How the error is measured:** on the simulator the exact curve is known. On real data we *hide*
some real readings, estimate them from the others, and compare with the hidden true value.
""")
    r.summary([
        "**Smooth curve (simulator): more points = much smaller error**, and Lagrange beats Newton's Forward "
        "with the same number of points, because its points sit on both sides of x.",
        f"**Real data: 2-4 points is best.** Rebuilding 5-min readings from 10-min data gives a mean error of "
        f"only {g10['lagrange_mae']:.2f} cm (Lagrange); from 60-min data {g60['lagrange_mae']:.2f} cm.",
        f"**Too many points hurts (Runge's phenomenon):** Newton's Forward error grows from "
        f"{p4['newton_forward_mae']:.2f} cm (4 points) to {p10['newton_forward_mae']:.2f} cm "
        f"({p10['n_points']} points).",
        f"**Same points, same answer:** Newton's Forward on centred points = Lagrange exactly "
        f"(worked example: both {ex['lagrange']:.4f} cm).",
    ])

    r.section("Table I1 - Simulator (exact curve known)",
              "Volume sampled every 60 min, estimated every 5 min in between, compared with the exact volume. "
              "Mean absolute error in litres.",
              table(["Points used", "Newton's Forward error (L)", "Lagrange error (L)"],
                    [[x["n_points"], num(x["newton_forward_mae"]), num(x["lagrange_mae"])] for x in sim]),
              "On a smooth curve every extra point helps a lot. Lagrange is more accurate because x sits in the "
              "middle of its points; Newton's Forward uses points only on one side.")

    r.section("Table I2 - Real Tank 1: rebuilding hidden readings (4 points)",
              "Keep only every 2nd / 3rd / 6th / 12th reading, hide the rest, estimate them, compare. "
              "Mean absolute error in cm (RMSE also given; it weighs big misses more).",
              table(["Data every", "Readings hidden", "Straight line (2 pts)", "Newton's Forward",
                     "Lagrange", "NF RMSE", "Lagrange RMSE"],
                    [[f"{x['data_every_min']} min", x["hidden"], f"{x['linear_mae']:.3f}",
                      f"{x['newton_forward_mae']:.3f}", f"{x['lagrange_mae']:.3f}",
                      f"{x['newton_forward_rmse']:.3f}", f"{x['lagrange_rmse']:.3f}"] for x in gap]),
              "Bigger gaps give bigger errors. Real readings move in 1-cm steps and jump at refills, so a "
              "straight line is already about as good as a curve. Lagrange stays close to it; Newton's "
              "Forward is a bit worse because all its points are on one side.")

    r.section("Table I3 - Real Tank 1: how many points to use? (30-min data)",
              "Mean absolute error in cm when the polynomial uses more and more readings.",
              table(["Points used", "Newton's Forward", "Lagrange", "Newton's Forward on centred points"],
                    [[x["n_points"], f"{x['newton_forward_mae']:.3f}", f"{x['lagrange_mae']:.3f}",
                      f"{x['newton_forward_centered_mae']:.3f}"] for x in pts]),
              "Newton's Forward error grows quickly with more points: a high-degree polynomial swings away from "
              "the data on the far side (Runge's phenomenon). The last two columns are identical: same points, "
              "same polynomial, same answer.")

    diff_rows = [[f"Δ^{k}y"] + [f"{v:.2f}" for v in row] + [""] * (len(ex["y_points"]) - len(row))
                 for k, row in enumerate(ex["difference_table"])]
    r.section(f"Worked example - level at {ex['at_clock']} during a refill",
              f"Four real readings (5 min apart, so h = 5 min). Estimate the level at t = {ex['at_min']:g} min, "
              "which lies between the first two readings, so p = (x - x0)/h = 0.5.\n\n"
              + table(["Time", "t (min)", "Level y (cm)"],
                      [[c, f"{x:.1f}", f"{yv:.2f}"] for c, x, yv in zip(ex["clocks"], ex["x_points"], ex["y_points"])],
                      "lrr")
              + "\n\n**Forward difference table:**\n\n"
              + table(["Row"] + [f"y{i}" for i in range(len(ex["y_points"]))], diff_rows, "l" + "r" * len(ex["y_points"])),
              table(["Method", "Estimate (cm)"],
                    [["Newton's Forward", f"{ex['newton_forward']:.4f}"], ["Lagrange", f"{ex['lagrange']:.4f}"],
                     ["Straight line", f"{ex['linear']:.4f}"]]),
              "Newton: y = y0 + pΔy0 + p(p-1)/2!·Δ²y0 + p(p-1)(p-2)/3!·Δ³y0. Both methods agree, as they use the "
              "same 4 points. This example can be checked by hand for the report.")

    r.text("*Generated by `python -m backend.interpolation_tables --out docs/interpolation_results.md` "
           "(add `--from-json` to reuse the saved tables instead of recomputing, ~1 min)*")
    return r.render()


def main(argv=None):
    from .report_format import save, show
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=DATA_FILE)
    ap.add_argument("--out", help="save the Markdown report here")
    ap.add_argument("--json", default=TABLES_JSON,
                    help="where the tables are saved as JSON for the API")
    ap.add_argument("--from-json", action="store_true",
                    help="build the report from the saved JSON instead of recomputing (~1 min)")
    args = ap.parse_args(argv)
    if args.from_json:
        with open(args.json, encoding="utf-8") as fh:
            tables = json.load(fh)
    else:
        tables = all_tables(args.csv)
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(tables, fh, indent=1)
    text = report(tables)
    save(text, args.out)
    show(text)


if __name__ == "__main__":
    main()
