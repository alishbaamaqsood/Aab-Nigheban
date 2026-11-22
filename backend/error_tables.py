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


# ---------------------------------------------------------------- pretty print
def _fmt(v, spec):
    return "-" if v is None else format(v, spec)


def print_tables(model: TankModel = DEFAULT_MODEL) -> None:
    print("\nTABLE 1 - Volume gained 0-720 min (integral of net flow), exact =",
          f"{model.exact_volume_change(0, 720):.6f} L")
    print(f"{'h':>5} {'n':>4} | {'Trapezoidal':>14} {'abs err':>11} {'order':>6} | "
          f"{'Simpson 1/3':>14} {'abs err':>11} {'order':>6}")
    for r in integration_error_table(model):
        print(f"{r['h_min']:>5} {r['n']:>4} | {r['trapezoidal']:>14.6f} {r['trap_abs_error']:>11.3e} "
              f"{_fmt(r.get('trap_order'), '6.2f'):>6} | {_fmt(r['simpson13'], '14.6f'):>14} "
              f"{_fmt(r['simp_abs_error'], '11.3e'):>11} {_fmt(r.get('simp_order'), '6.2f'):>6}")

    print("\nTABLE 2 - Average volume 0-960 min (00:00-16:00), exact =",
          f"{model.exact_average_volume(0, 960):.6f} L")
    print(f"{'h':>5} {'n':>4} | {'Trapezoidal':>14} {'abs err':>11} | {'Simpson 1/3':>14} {'abs err':>11}")
    for r in average_level_error_table(model):
        print(f"{r['h_min']:>5} {r['n']:>4} | {r['trapezoidal']:>14.6f} {r['trap_abs_error']:>11.3e} | "
              f"{r['simpson13']:>14.6f} {r['simp_abs_error']:>11.3e}")

    print("\nTABLE 3 - When does the tank cross full / low? (tol = 1e-6 min)")
    print(f"{'event':<16} {'exact':>12} {'clock':>6} | {'Bisection':>12} {'it':>3} {'abs err':>10} | "
          f"{'Newton-R':>12} {'it':>3} {'abs err':>10}")
    for r in root_error_table(model):
        print(f"{r['event']:<16} {r['exact_min']:>12.6f} {r['exact_clock']:>6} | "
              f"{r['bisection_min']:>12.6f} {r['bisection_iters']:>3} {r['bisection_abs_error']:>10.2e} | "
              f"{r['newton_min']:>12.6f} {r['newton_iters']:>3} {r['newton_abs_error']:>10.2e}")

    print("\nTABLE 4 - Iterations vs tolerance (first 'full' crossing, 60-min bracket)")
    print(f"{'tol':>8} | {'Bisection it':>12} {'abs err':>10} | {'Newton it':>9} {'abs err':>10}")
    for r in tolerance_table(model):
        print(f"{r['tol']:>8.0e} | {r['bisection_iters']:>12} {r['bisection_abs_error']:>10.2e} | "
              f"{r['newton_iters']:>9} {r['newton_abs_error']:>10.2e}")


if __name__ == "__main__":
    print_tables()
