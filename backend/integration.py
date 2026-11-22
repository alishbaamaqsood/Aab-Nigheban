"""
Numerical integration  (Back End II - Alishba)

Methods: Trapezoidal rule, Simpson's 1/3 rule.

All functions take plain lists / numpy arrays, so the same code runs on
simulated data and on Fiza's cleaned real data.

Uses in AquaGuard
-----------------
* Simulated data: integrate net flow (inflow - outflow) -> change in volume.
* Real data:      integrate level over time / duration -> average level.
"""

import numpy as np


# ---------------------------------------------------------------- helpers
def _as_array(y) -> np.ndarray:
    arr = np.asarray(y, dtype=float)
    if arr.ndim != 1:
        raise ValueError("values must be a 1-D list")
    if np.isnan(arr).any():
        raise ValueError("values contain NaN (fill gaps with interpolation first)")
    return arr


def step_size(x, rtol: float = 1e-6) -> float:
    """Return the common spacing h of x; raise if x is not equally spaced."""
    x = _as_array(x)
    if len(x) < 2:
        raise ValueError("need at least 2 points")
    d = np.diff(x)
    h = d[0]
    if h <= 0 or not np.allclose(d, h, rtol=rtol, atol=1e-9):
        raise ValueError("time points must be increasing and equally spaced")
    return float(h)


def _resolve_h(y, h, x) -> float:
    if x is not None:
        if len(x) != len(y):
            raise ValueError("time and values must have the same length")
        return step_size(x)
    if h is None or h <= 0:
        raise ValueError("give either a positive step h or the time points x")
    return float(h)


# ---------------------------------------------------------------- methods
def trapezoidal(y, h: float | None = None, x=None) -> float:
    """
    Composite trapezoidal rule:
        I = h/2 * [y0 + 2(y1 + ... + y_{n-1}) + yn]
    """
    y = _as_array(y)
    h = _resolve_h(y, h, x)
    if len(y) < 2:
        raise ValueError("trapezoidal rule needs at least 2 points")
    return float(h / 2 * (y[0] + 2 * y[1:-1].sum() + y[-1]))


def simpson_13(y, h: float | None = None, x=None) -> float:
    """
    Composite Simpson's 1/3 rule (number of intervals n must be EVEN):
        I = h/3 * [y0 + 4(y1 + y3 + ...) + 2(y2 + y4 + ...) + yn]
    """
    y = _as_array(y)
    h = _resolve_h(y, h, x)
    n = len(y) - 1
    if n < 2 or n % 2 != 0:
        raise ValueError(f"Simpson's 1/3 needs an even number of intervals (got {n})")
    return float(h / 3 * (y[0] + 4 * y[1:-1:2].sum() + 2 * y[2:-1:2].sum() + y[-1]))


def simpson_13_any(y, h: float | None = None, x=None) -> tuple[float, bool]:
    """
    Simpson's 1/3 that also accepts an ODD number of intervals (real data):
    Simpson on the first n-1 intervals + trapezoidal on the last one.
    Returns (integral, used_trapezoid_for_last_interval).
    """
    y = _as_array(y)
    h = _resolve_h(y, h, x)
    n = len(y) - 1
    if n % 2 == 0:
        return simpson_13(y, h), False
    if n == 1:
        return trapezoidal(y, h), True
    return simpson_13(y[:-1], h) + trapezoidal(y[-2:], h), True


METHODS = {"trapezoidal": trapezoidal, "simpson13": simpson_13}


def integrate_function(f, a: float, b: float, n: int, method: str = "trapezoidal") -> float:
    """Integrate a Python function f on [a, b] using n equal intervals."""
    if method not in METHODS:
        raise ValueError(f"method must be one of {list(METHODS)}")
    if n < 1:
        raise ValueError("n must be >= 1")
    x = np.linspace(a, b, n + 1)
    return METHODS[method](f(x), h=(b - a) / n)


# ---------------------------------------------------------------- tank use-cases
def volume_change(time, net_flow, method: str = "trapezoidal") -> float:
    """Change in tank volume = integral of net flow over time."""
    if method == "simpson13":
        return simpson_13_any(net_flow, x=time)[0]
    if method == "trapezoidal":
        return trapezoidal(net_flow, x=time)
    raise ValueError(f"method must be one of {list(METHODS)}")


def cumulative_trapezoidal(time, net_flow, v0: float = 0.0) -> list[float]:
    """Running volume V(t_i) = v0 + integral of net flow up to t_i (for graphs)."""
    y = _as_array(net_flow)
    h = _resolve_h(y, None, time)
    steps = h / 2 * (y[:-1] + y[1:])
    return (v0 + np.concatenate([[0.0], np.cumsum(steps)])).tolist()


def average_level(time, level, method: str = "trapezoidal") -> float:
    """Average tank level over the time span = (1/T) * integral of level dt."""
    t = _as_array(time)
    span = t[-1] - t[0]
    if span <= 0:
        raise ValueError("time span must be positive")
    if method == "simpson13":
        integral = simpson_13_any(level, x=t)[0]
    elif method == "trapezoidal":
        integral = trapezoidal(level, x=t)
    else:
        raise ValueError(f"method must be one of {list(METHODS)}")
    return integral / span
