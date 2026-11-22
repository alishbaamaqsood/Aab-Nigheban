"""
Error tables  (Back End II - Alishba)

Every table compares a numerical answer with the EXACT answer from the
simulator, so the errors here are true errors (not estimates).

Run:  python -m backend.error_tables
"""

import math

import numpy as np

from .simulator import TankModel, DEFAULT_MODEL
from .integration import integrate_function, trapezoidal, simpson_13
from .root_finding import bisection, newton_raphson, find_brackets, format_time

STEP_SIZES = [240, 120, 60, 30, 15, 5]   # minutes; all divide 720 into an even count


def integration_error_table(model: TankModel = DEFAULT_MODEL, a: float = 0.0, b: float = 720.0,
                            steps=STEP_SIZES) -> list[dict]:
    """
    Volume gained while filling (t = a..b) = integral of net flow.
    Compares Trapezoidal vs Simpson's 1/3 for several step sizes h.
    """
    exact = model.exact_volume_change(a, b)
    rows, prev = [], None
    for h in steps:
        n = int(round((b - a) / h))
        trap = integrate_function(model.net_flow, a, b, n, "trapezoidal")
        simp = integrate_function(model.net_flow, a, b, n, "simpson13") if n % 2 == 0 else None
        row = {
            "h_min": h, "n": n, "exact": exact,
            "trapezoidal": trap, "trap_abs_error": abs(trap - exact),
            "trap_rel_error_pct": 100 * abs(trap - exact) / abs(exact),
            "simpson13": simp,
            "simp_abs_error": None if simp is None else abs(simp - exact),
            "simp_rel_error_pct": None if simp is None else 100 * abs(simp - exact) / abs(exact),
        }
        # observed order of convergence p = log(e_prev/e) / log(h_prev/h)
        if prev is not None:
            r = math.log(prev["h_min"] / h)
            row["trap_order"] = _order(prev["trap_abs_error"], row["trap_abs_error"], r)
            row["simp_order"] = _order(prev["simp_abs_error"], row["simp_abs_error"], r)
        rows.append(row)
        prev = row
    return rows


def _order(e_prev, e, log_ratio):
    if not e_prev or not e or e < 1e-12:
        return None
    return math.log(e_prev / e) / log_ratio


def average_level_error_table(model: TankModel = DEFAULT_MODEL, a: float = 0.0, b: float = 960.0,
                              steps=STEP_SIZES) -> list[dict]:
    """Average tank volume 00:00-16:00 from the sampled volume curve (a full 24 h
    window is periodic, where both rules become exact, so it would hide the errors)."""
    exact = model.exact_average_volume(a, b)
    rows = []
    for h in steps:
        n = int(round((b - a) / h))
        x = np.linspace(a, b, n + 1)
        v = model.volume(x)
        trap = trapezoidal(v, h=h) / (b - a)
        simp = simpson_13(v, h=h) / (b - a)
        rows.append({"h_min": h, "n": n, "exact": exact,
                     "trapezoidal": trap, "trap_abs_error": abs(trap - exact),
                     "simpson13": simp, "simp_abs_error": abs(simp - exact)})
    return rows


def root_error_table(model: TankModel = DEFAULT_MODEL, targets: dict | None = None,
                     duration: float = 1440.0, scan_step: float = 60.0, tol: float = 1e-6) -> list[dict]:
    """
    For each threshold (full / low) and each crossing during the day:
    exact time vs Bisection vs Newton-Raphson (root, iterations, true error).
    Brackets come from an hourly scan + IVT, like on real readings.
    """
    targets = targets or {"full": model.full_level, "low": model.low_level}
    grid = np.arange(0.0, duration + scan_step / 2, scan_step)
    rows = []
    for name, target in targets.items():
        g = lambda t, T=target: model.volume(t) - T
        exact_times = model.exact_crossing_times(target, duration)
        for (a, b, direction), exact in zip(find_brackets(grid, g(grid)), exact_times):
            bis = bisection(g, a, b, tol=tol)
            nr = newton_raphson(g, (a + b) / 2, df=model.volume_rate, tol=tol)
            rows.append({
                "event": f"{name} ({direction})", "target_L": target, "bracket": [a, b],
                "exact_min": exact, "exact_clock": format_time(exact),
                "bisection_min": bis.root, "bisection_iters": bis.iterations,
                "bisection_abs_error": None if bis.root is None else abs(bis.root - exact),
                "newton_min": nr.root, "newton_iters": nr.iterations,
                "newton_abs_error": None if nr.root is None else abs(nr.root - exact),
            })
    return rows


def tolerance_table(model: TankModel = DEFAULT_MODEL, tols=(1e-2, 1e-4, 1e-6, 1e-8, 1e-10)) -> list[dict]:
    """Iterations needed vs tolerance, for the first 'full' crossing."""
    target = model.full_level
    exact = model.exact_crossing_times(target)[0]
    a, b = math.floor(exact / 60) * 60.0, math.floor(exact / 60) * 60.0 + 60.0
    g = lambda t: model.volume(t) - target
    rows = []
    for tol in tols:
        bis = bisection(g, a, b, tol=tol, max_iter=200)
        nr = newton_raphson(g, (a + b) / 2, df=model.volume_rate, tol=tol)
        rows.append({"tol": tol,
                     "bisection_iters": bis.iterations, "bisection_abs_error": abs(bis.root - exact),
                     "newton_iters": nr.iterations, "newton_abs_error": abs(nr.root - exact)})
    return rows


def all_tables(model: TankModel = DEFAULT_MODEL) -> dict:
    return {
        "integration_volume_change": integration_error_table(model),
        "integration_average_volume": average_level_error_table(model),
        "root_finding": root_error_table(model),
        "root_finding_tolerance": tolerance_table(model),
    }


# ---------------------------------------------------------------- report
def markdown_report(model: TankModel = DEFAULT_MODEL) -> str:
    from .report_format import Report, table, num

    integ = integration_error_table(model)
    avg = average_level_error_table(model)
    roots = root_error_table(model)
    tols = tolerance_table(model)
    h5 = next(r for r in integ if r["h_min"] == 5)
    full = next(r for r in roots if r["event"].startswith("full (rising)"))

    r = Report("Back End II - Error Tables (Simulated Tank)", f"""
These tables test **Integration** (Trapezoidal, Simpson's 1/3) and **Root Finding** (Bisection,
Newton-Raphson) on the **simulated tank**, where the exact answer is known from a formula. So every
error below is the *true* error.

**Simulated tank:** net flow q(t) = {model.amp:g}·sin(2πt/{model.period:g}) L/min (fills by day, drains by
night), starts at {model.v0:g} L, size {model.capacity:g} L, "full" alert at {model.full_level:g} L,
"low" alert at {model.low_level:g} L. Time t is in minutes from midnight; h is the step size.
""")
    r.summary([
        f"**Simpson's 1/3 is far more accurate than Trapezoidal.** With readings every 5 min its error is "
        f"{num(h5['simp_abs_error'])} L, against {num(h5['trap_abs_error'])} L for Trapezoidal.",
        "**Halving the step:** Trapezoidal error drops ~4x (order 2), Simpson's ~16x (order 4), "
        "exactly as theory says.",
        f"**Tank becomes full at {full['exact_clock']}.** Bisection needed {full['bisection_iters']} iterations, "
        f"Newton-Raphson only {full['newton_iters']}, for the same accuracy.",
        "**Newton-Raphson barely needs more steps for tighter tolerance**, Bisection needs about 3-4 more "
        "for every 10x tighter tolerance.",
    ])

    r.section(
        "Table 1 - Water gained while filling (00:00-12:00)",
        f"Integral of net flow from t = 0 to 720 min. **Exact answer = {model.exact_volume_change(0, 720):.6f} L.**",
        table(["Step h (min)", "Intervals n", "Trapezoidal (L)", "Trap. error", "Trap. order",
               "Simpson 1/3 (L)", "Simp. error", "Simp. order"],
              [[x["h_min"], x["n"], f"{x['trapezoidal']:.6f}", num(x["trap_abs_error"]), num(x.get("trap_order"), 2),
                "–" if x["simpson13"] is None else f"{x['simpson13']:.6f}", num(x["simp_abs_error"]),
                num(x.get("simp_order"), 2)] for x in integ]),
        "Error falls as h gets smaller, much faster for Simpson's. \"Order\" ~2 and ~4 confirm the theory. "
        "Simpson's is blank for n = 3 because it needs an even number of intervals.")

    r.section(
        "Table 2 - Average volume (00:00-16:00)",
        f"Average = (1/T)·∫V(t)dt over 0-960 min, from sampled volumes. "
        f"**Exact answer = {model.exact_average_volume(0, 960):.6f} L.**",
        table(["Step h (min)", "Intervals n", "Trapezoidal (L)", "Trap. error", "Simpson 1/3 (L)", "Simp. error"],
              [[x["h_min"], x["n"], f"{x['trapezoidal']:.6f}", num(x["trap_abs_error"]),
                f"{x['simpson13']:.6f}", num(x["simp_abs_error"])] for x in avg]),
        "Same pattern as Table 1: Simpson's 1/3 is accurate even with few readings.")

    r.section(
        "Table 3 - When does the tank cross full / low? (tolerance 10⁻⁶ min)",
        "IVT check first (sign change in an hourly scan), then both methods refine the time. "
        "*Rising* = tank filling past the level, *falling* = draining past it.",
        table(["Event", "Level (L)", "Exact time", "Exact (min)", "Bisection (min)", "Bis. iters", "Bis. error",
               "Newton-R (min)", "NR iters", "NR error"],
              [[x["event"], f"{x['target_L']:g}", x["exact_clock"], f"{x['exact_min']:.6f}",
                f"{x['bisection_min']:.6f}", x["bisection_iters"], num(x["bisection_abs_error"]),
                f"{x['newton_min']:.6f}", x["newton_iters"], num(x["newton_abs_error"])] for x in roots]),
        "Both methods find every crossing. Newton-Raphson needs about 6x fewer iterations and is even "
        "more accurate.")

    r.section(
        "Table 4 - Iterations needed vs tolerance",
        f"First \"full\" crossing ({full['exact_clock']}), starting from a 60-min bracket.",
        table(["Tolerance", "Bisection iters", "Bisection error", "Newton-R iters", "Newton-R error"],
              [[f"{x['tol']:.0e}", x["bisection_iters"], num(x["bisection_abs_error"]),
                x["newton_iters"], num(x["newton_abs_error"])] for x in tols]),
        "Bisection halves the bracket each step (linear convergence), so iterations grow steadily. "
        "Newton-Raphson converges quadratically: the number of correct digits roughly doubles each step.")

    r.text("*Generated by `python -m backend.error_tables --out docs/error_tables.md`*")
    return r.render()


def main(argv=None):
    import argparse
    from .report_format import save, show
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="save the Markdown report here")
    args = ap.parse_args(argv)
    text = markdown_report()
    save(text, args.out)
    show(text)


if __name__ == "__main__":
    main()
