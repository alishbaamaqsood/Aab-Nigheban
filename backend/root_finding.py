"""
IVT check + Root finding  (Back End II - Alishba)

Question answered: "At exactly what time does the tank become full / low?"
We solve  g(t) = level(t) - target = 0.

Steps
-----
1. IVT check: if g(a) and g(b) have opposite signs and g is continuous,
   a root exists in [a, b]  (Intermediate Value Theorem).
2. Bisection      - always converges inside a valid bracket, slow (linear).
3. Newton-Raphson - needs g'(t), very fast (quadratic) near the root.
"""

from dataclasses import dataclass, field, asdict

import numpy as np


@dataclass
class RootResult:
    method: str
    root: float | None
    iterations: int
    converged: bool
    message: str = ""
    history: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------- IVT
def ivt_check(f, a: float, b: float) -> dict:
    """Intermediate Value Theorem check on [a, b]."""
    fa, fb = float(f(a)), float(f(b))
    has_root = fa * fb <= 0
    if fa == 0 or fb == 0:
        reason = "an endpoint is already a root"
    elif has_root:
        reason = "f(a) and f(b) have opposite signs, so a root exists in [a, b]"
    else:
        reason = "f(a) and f(b) have the same sign, so IVT does not guarantee a root"
    return {"a": a, "b": b, "f_a": fa, "f_b": fb, "has_root": has_root, "reason": reason}


def find_brackets(t, g_values) -> list[tuple[float, float, str]]:
    """
    Scan sampled values of g and return every interval [t_i, t_{i+1}] where
    the sign changes. Direction is 'rising' (tank filling past the target)
    or 'falling' (tank draining past it).

    Readings exactly equal to the target (g = 0) are stepped over: the bracket
    runs from the last reading on one side to the first reading on the other
    side, so a level that merely touches the target is not counted.
    """
    t = np.asarray(t, dtype=float)
    g = np.asarray(g_values, dtype=float)
    nz = np.flatnonzero(g != 0)
    brackets = []
    for i, j in zip(nz[:-1], nz[1:]):
        if g[i] * g[j] < 0:
            direction = "rising" if g[j] > g[i] else "falling"
            brackets.append((float(t[i]), float(t[j]), direction))
    return brackets


# ---------------------------------------------------------------- derivative
def numerical_derivative(f, x: float, h: float = 1e-3) -> float:
    """Central difference f'(x) = [f(x+h) - f(x-h)] / 2h."""
    return (float(f(x + h)) - float(f(x - h))) / (2 * h)


# ---------------------------------------------------------------- methods
def bisection(f, a: float, b: float, tol: float = 1e-6, max_iter: int = 100) -> RootResult:
    """Bisection: halve the bracket until its half-width < tol."""
    check = ivt_check(f, a, b)
    if not check["has_root"]:
        return RootResult("bisection", None, 0, False, "IVT failed: " + check["reason"])
    fa = check["f_a"]
    if fa == 0:
        return RootResult("bisection", a, 0, True, "a is a root")
    if check["f_b"] == 0:
        return RootResult("bisection", b, 0, True, "b is a root")

    history = []
    for i in range(1, max_iter + 1):
        c = (a + b) / 2
        fc = float(f(c))
        history.append({"iter": i, "a": a, "b": b, "c": c, "f_c": fc, "error_bound": (b - a) / 2})
        if fc == 0 or (b - a) / 2 < tol:
            return RootResult("bisection", c, i, True, "converged", history)
        if fa * fc < 0:
            b = c
        else:
            a, fa = c, fc
    return RootResult("bisection", (a + b) / 2, max_iter, False, "max iterations reached", history)


def newton_raphson(f, x0: float, df=None, tol: float = 1e-6, max_iter: int = 50,
                   bounds: tuple[float, float] | None = None) -> RootResult:
    """
    Newton-Raphson: x_{n+1} = x_n - f(x_n) / f'(x_n).
    df: exact derivative (simulated data). If None, a central difference is used
        (real data, where f comes from an interpolated curve).
    bounds: optional [a, b]; if an iterate leaves it, we stop and report failure.
    """
    deriv = df if df is not None else (lambda x: numerical_derivative(f, x))
    x = float(x0)
    history = []
    for i in range(1, max_iter + 1):
        fx = float(f(x))
        if fx == 0:
            return RootResult("newton_raphson", x, i - 1, True, "landed exactly on a root", history)
        dfx = float(deriv(x))
        if dfx == 0:
            return RootResult("newton_raphson", None, i, False, "zero derivative (flat curve)", history)
        x_new = x - fx / dfx
        history.append({"iter": i, "x": x, "f_x": fx, "df_x": dfx, "x_new": x_new, "step": abs(x_new - x)})
        # small slack so a root sitting exactly on the bracket edge is not rejected by rounding
        if bounds is not None and not (bounds[0] - tol <= x_new <= bounds[1] + tol):
            return RootResult("newton_raphson", None, i, False, "iterate left the bracket", history)
        if abs(x_new - x) < tol:
            return RootResult("newton_raphson", x_new, i, True, "converged", history)
        x = x_new
    return RootResult("newton_raphson", x, max_iter, False, "max iterations reached", history)


# ---------------------------------------------------------------- data helpers
def data_to_function(time, level):
    """
    Turn sampled (time, level) readings into a continuous function.
    Piecewise-linear by default; you can pass Fiza's interpolation function
    instead to find_crossing_times(..., level_fn=...).
    """
    t = np.asarray(time, dtype=float)
    y = np.asarray(level, dtype=float)
    return lambda x: np.interp(x, t, y)


def find_crossing_times(time, level, target: float, method: str = "both", tol: float = 1e-6,
                        level_fn=None, level_derivative=None) -> list[dict]:
    """
    Find every time the level crosses `target`.

    1. Scan the readings for sign changes of level - target (brackets).
    2. Run the IVT check on each bracket.
    3. Refine with bisection and/or Newton-Raphson (started at bracket midpoint).
    """
    if method not in ("bisection", "newton_raphson", "both"):
        raise ValueError("method must be 'bisection', 'newton_raphson' or 'both'")
    t = np.asarray(time, dtype=float)
    y = np.asarray(level, dtype=float)
    if len(t) != len(y) or len(t) < 2:
        raise ValueError("time and level must have the same length (>= 2)")

    fn = level_fn if level_fn is not None else data_to_function(t, y)
    g = lambda x: fn(x) - target
    dg = level_derivative

    crossings = []
    for a, b, direction in find_brackets(t, y - target):
        item = {"bracket": [a, b], "direction": direction, "ivt": ivt_check(g, a, b)}
        if method in ("bisection", "both"):
            item["bisection"] = bisection(g, a, b, tol=tol).to_dict()
        if method in ("newton_raphson", "both"):
            item["newton_raphson"] = newton_raphson(g, (a + b) / 2, df=dg, tol=tol, bounds=(a, b)).to_dict()
        crossings.append(item)
    return crossings


def format_time(minutes: float, start_hour: int = 0) -> str:
    """Minutes since start -> 'HH:MM' clock time (e.g. 553.1 -> '09:13')."""
    total = int(round(minutes)) + start_hour * 60
    return f"{(total // 60) % 24:02d}:{total % 60:02d}"
