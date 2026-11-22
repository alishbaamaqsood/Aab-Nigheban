"""
Interpolation  (Back End I)

Methods: Newton's Forward Difference, Lagrange.

Uses in AquaGuard
-----------------
* Estimate the tank level BETWEEN two readings (e.g. at 07:42:30).
* Rebuild missing readings in short gaps.
* Give root finding a smooth level curve (make_level_function -> level_fn).

Key facts (viva)
----------------
* Through the same n points there is only ONE polynomial of degree n-1, so
  Newton's Forward and Lagrange give the same value on the same points.
  They differ in HOW it is computed and WHICH points are natural to use:
    - Newton's Forward needs equally spaced x, builds a difference table and
      starts from the point just left of x, going forward.
    - Lagrange works with any spacing; we use the points centred around x.
* Few points (3-5) are best. More points -> higher degree -> the polynomial
  can swing between readings (Runge's phenomenon), so error grows again.
"""

import bisect
import math

import numpy as np

from .integration import step_size


# ---------------------------------------------------------------- helpers
def _points(x_points, y_points):
    xp = np.asarray(x_points, dtype=float)
    yp = np.asarray(y_points, dtype=float)
    if xp.ndim != 1 or xp.shape != yp.shape:
        raise ValueError("x_points and y_points must be 1-D lists of the same length")
    if len(xp) < 2:
        raise ValueError("need at least 2 points")
    if np.isnan(xp).any() or np.isnan(yp).any():
        raise ValueError("points contain NaN")
    return xp, yp


def forward_differences(y_points) -> list[list[float]]:
    """Forward difference table: row k holds the k-th differences (delta^k y)."""
    table = [list(map(float, y_points))]
    while len(table[-1]) > 1:
        prev = table[-1]
        table.append([prev[i + 1] - prev[i] for i in range(len(prev) - 1)])
    return table


# ---------------------------------------------------------------- methods
def newton_forward(x_points, y_points, x):
    """
    Newton's Forward Difference formula (equally spaced x):
        p = (x - x0) / h
        y(x) = y0 + p*D y0 + p(p-1)/2! * D^2 y0 + p(p-1)(p-2)/3! * D^3 y0 + ...
    x may be a number or a list/array.
    """
    xp, yp = _points(x_points, y_points)
    h = step_size(xp)
    table = forward_differences(yp)
    x = np.asarray(x, dtype=float)
    p = (x - xp[0]) / h
    result = np.full_like(p, table[0][0], dtype=float)
    term = np.ones_like(p, dtype=float)
    for k in range(1, len(xp)):
        term = term * (p - (k - 1)) / k
        result = result + term * table[k][0]
    return float(result) if result.ndim == 0 else result


def lagrange(x_points, y_points, x):
    """
    Lagrange interpolation (any spacing, distinct x):
        y(x) = sum_i  y_i * prod_{j != i} (x - x_j) / (x_i - x_j)
    x may be a number or a list/array.
    """
    xp, yp = _points(x_points, y_points)
    if len(np.unique(xp)) != len(xp):
        raise ValueError("x_points must be distinct")
    x = np.asarray(x, dtype=float)
    result = np.zeros_like(x, dtype=float)
    for i in range(len(xp)):
        basis = np.ones_like(x, dtype=float)
        for j in range(len(xp)):
            if j != i:
                basis = basis * (x - xp[j]) / (xp[i] - xp[j])
        result = result + yp[i] * basis
    return float(result) if result.ndim == 0 else result


METHODS = {"newton_forward": newton_forward, "lagrange": lagrange}
DEFAULT_WINDOW = {"newton_forward": "forward", "lagrange": "centered"}


# ---------------------------------------------------------------- on readings
def choose_window(t, x: float, n: int, kind: str = "centered") -> slice:
    """
    Pick n consecutive readings to interpolate x from.
      forward : start at the reading just left of x, go forward (Newton's Forward)
      centered: half the points on each side of x (Lagrange)
    The window is shifted inward at the ends of the data.
    """
    t = np.asarray(t, dtype=float)
    if n < 2 or n > len(t):
        raise ValueError(f"n_points must be between 2 and {len(t)}")
    i = int(np.searchsorted(t, x, side="right")) - 1        # reading just left of x
    i = min(max(i, 0), len(t) - 1)
    if kind == "forward":
        start = i
    elif kind == "centered":
        start = i - (n // 2 - 1)
    else:
        raise ValueError("kind must be 'forward' or 'centered'")
    start = min(max(start, 0), len(t) - n)
    return slice(start, start + n)


def interpolate_at(t, y, x, method: str = "lagrange", n_points: int = 4, window: str | None = None) -> float:
    """Level at time x from the n nearest readings (t equally spaced)."""
    if method not in METHODS:
        raise ValueError(f"method must be one of {list(METHODS)}")
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    w = choose_window(t, x, n_points, window or DEFAULT_WINDOW[method])
    return METHODS[method](t[w], y[w], x)


def make_level_function(time, level, method: str = "lagrange", n_points: int = 4):
    """
    Continuous level curve for root finding (pass as level_fn=...).
    Works on data with gaps: x only uses readings from its own continuous piece.
    """
    from .real_data import split_segments  # local import avoids a cycle
    segments = split_segments(time, level)
    if not segments:
        raise ValueError("need at least 2 readings")
    starts = [float(ts[0]) for ts, _ in segments]

    def f(x):
        k = max(bisect.bisect_right(starts, float(x)) - 1, 0)
        ts, ys = segments[k]
        n = min(n_points, len(ts))
        return interpolate_at(ts, ys, float(x), method, n)

    return f


# ---------------------------------------------------------------- error check
def holdout_test(time, level, keep_every: int, method: str = "lagrange", n_points: int = 4,
                 window: str | None = None) -> dict:
    """
    Error check on real data: keep every k-th reading, hide the rest, estimate
    the hidden readings from the kept ones and compare with the true values.
    keep_every=2 on 5-min data -> rebuild 5-min readings from 10-min data, etc.
    """
    from .real_data import split_segments
    errors = []
    for ts, ys in split_segments(time, level):
        kept = np.arange(0, len(ts), keep_every)
        if len(kept) < n_points:
            continue
        tk, yk = ts[kept], ys[kept]
        hidden = [i for i in range(kept[0], kept[-1]) if i % keep_every != 0]
        for i in hidden:
            est = interpolate_at(tk, yk, ts[i], method, n_points, window)
            errors.append(est - ys[i])
    e = np.abs(np.asarray(errors))
    return {"method": method, "n_points": n_points, "keep_every": keep_every,
            "window": window or DEFAULT_WINDOW[method], "count": int(len(e)),
            "mae": float(e.mean()) if len(e) else None,
            "rmse": float(math.sqrt((e ** 2).mean())) if len(e) else None,
            "max": float(e.max()) if len(e) else None}


def simulator_test(method: str = "lagrange", n_points: int = 4, sample_step: float = 60.0,
                   window: str | None = None, model=None) -> dict:
    """
    Error against the EXACT simulator curve: sample V(t) every `sample_step`
    minutes, interpolate every 5 minutes, compare with the exact V(t).
    """
    from .simulator import DEFAULT_MODEL
    model = model or DEFAULT_MODEL
    t = np.arange(0.0, 1440.0 + 1e-9, sample_step)
    y = model.volume(t)
    xs = [x for x in np.arange(0.0, 1440.0, 5.0) if x % sample_step != 0]
    e = np.abs([interpolate_at(t, y, x, method, n_points, window) - float(model.volume(x)) for x in xs])
    return {"method": method, "n_points": n_points, "sample_step": sample_step,
            "window": window or DEFAULT_WINDOW[method], "count": len(e),
            "mae": float(e.mean()), "max": float(e.max())}
