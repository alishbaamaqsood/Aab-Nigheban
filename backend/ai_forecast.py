"""
AI forecast  (Back End I - extension)

Question: "Looking at the last 2 hours, what will the tank level be in
30 min, 1 h, 2 h, 3 h and 6 h, and when will it run low?"

How the data is used
--------------------
* One sample = the last 6 hours of readings (5-min steps) ending at time t.
  Features: current level, how much the level moved in the last 30 min,
  1 h, 3 h and 6 h, and the hour of day (sin/cos, so 23:55 is close to 00:00).
  Targets: change in level after each horizon.
  (Raw 5-min readings as features and "same time yesterday" features were
  tried too; both did worse on validation, see docs/forecast_results.txt.)
* Split by TIME, never shuffled (the future must not leak into training):
    train      = first 30 days      (model fitting)
    validation = last 7 of those    (choosing the model and k)
    test       = remaining days     (final, untouched score)

Methods (all plain numpy, so the deployed API needs no extra libraries)
-------
Baselines (no learning; an ML model is only useful if it beats them):
* Naive forecast       - "level stays the same" (also called persistence)
* Linear trend         - continue the recent slope (trend extrapolation)
ML models:
* k-NN         - find the k most similar past situations, take the median
                 (or mean) of what happened next
* Ridge        - linear regression with a small penalty on the weights
* Shrunk k-NN  - lambda * k-NN change, lambda chosen per horizon on validation
                 (lambda = 0 is the baseline, 1 is plain k-NN). Short horizons
                 lean on "no change", long horizons on k-NN.
Random Forest and Gradient Boosting (scikit-learn) are compared offline in
backend/forecast_tables.py; they are not used by the API.
"""

import math
from dataclasses import dataclass

import numpy as np

from .real_data import split_segments

STEP_MIN = 5.0
HORIZONS = (6, 12, 24, 36, 72)          # steps ahead: 30 min, 1 h, 2 h, 3 h, 6 h
HISTORY = 73                            # 6 h of history (+ current reading)
LAGS = (6, 12, 36, 72)                  # level change over the last 30 min, 1 h, 3 h, 6 h
TREND_WINDOW = 24                       # readings kept for the trend model
LEVEL_MIN, LEVEL_MAX = 0.0, 69.0        # physical range of the water level (cm)
TRAIN_DAYS, VALID_DAYS = 30, 7
WITHIN_CM = 2.0                         # "accurate" = within +-2 cm


# ---------------------------------------------------------------- dataset
@dataclass
class Dataset:
    X: np.ndarray          # features
    Y: np.ndarray          # level change at each horizon
    t: np.ndarray          # time of the last reading in the window (minutes)
    level: np.ndarray      # current level
    window: np.ndarray     # last TREND_WINDOW levels (for the trend model)


def features(history: np.ndarray, t_now: float, t0_minute_of_day: float = 0.0) -> np.ndarray:
    """history: the last HISTORY levels, oldest first, ending with the current one."""
    cur = history[-1]
    ang = 2 * math.pi * ((t_now + t0_minute_of_day) % 1440) / 1440
    return np.array([cur] + [cur - history[-1 - k] for k in LAGS] + [math.sin(ang), math.cos(ang)])


def build_dataset(time, level, horizons=HORIZONS, t0_minute_of_day: float = 0.0,
                  need_future: bool = True) -> Dataset:
    X, Y, T, L, W = [], [], [], [], []
    hmax = max(horizons) if need_future else 0
    for ts, ys in split_segments(time, level, STEP_MIN):
        for i in range(HISTORY - 1, len(ts) - hmax):
            hist = ys[i - HISTORY + 1:i + 1]
            X.append(features(hist, ts[i], t0_minute_of_day))
            Y.append([ys[i + h] - ys[i] for h in horizons] if need_future else [0.0] * len(horizons))
            T.append(ts[i]); L.append(ys[i]); W.append(hist[-TREND_WINDOW:])
    if not X:
        raise ValueError("not enough continuous readings (need 6 h without a gap)")
    return Dataset(np.array(X), np.array(Y), np.array(T), np.array(L), np.array(W))


def subset(d: Dataset, mask) -> Dataset:
    return Dataset(d.X[mask], d.Y[mask], d.t[mask], d.level[mask], d.window[mask])


# ---------------------------------------------------------------- models
class Persistence:
    """Naive (persistence) forecast: the level stays where it is now."""
    name = "Naive forecast (baseline)"

    def fit(self, d: Dataset):
        self.n_out = d.Y.shape[1]
        return self

    def predict(self, d: Dataset) -> np.ndarray:
        return np.zeros((len(d.X), self.n_out))


class Trend:
    """Linear trend extrapolation: least-squares slope of the last `last` readings, continued forward."""
    def __init__(self, last: int = 12, horizons=HORIZONS):
        self.last, self.horizons = last, np.asarray(horizons, float)
        self.name = f"Linear trend, last {last * 5:.0f} min (baseline)"

    def fit(self, d: Dataset):
        return self

    def predict(self, d: Dataset) -> np.ndarray:
        w = d.window[:, -self.last:]
        x = np.arange(self.last) - (self.last - 1) / 2
        slope = (w * x).sum(axis=1) / (x * x).sum()            # cm per step
        return slope[:, None] * self.horizons[None, :]


class _Scaled:
    def _fit_scale(self, X):
        self.mu = X.mean(axis=0)
        self.sd = X.std(axis=0)
        self.sd[self.sd == 0] = 1.0

    def _scale(self, X):
        return (X - self.mu) / self.sd


class KNN(_Scaled):
    """
    k-Nearest Neighbours regression.
    Distance = Euclidean on standardised features. Prediction = median (or mean)
    of the k neighbours' future level changes. The median suits the MAE score:
    when most similar moments had no change, it predicts no change.
    exclude_minutes: ignore stored samples this close in time to the query
    (so a forecast never 'remembers' its own answer).
    """
    def __init__(self, k: int = 10, agg: str = "median", exclude_minutes: float = 0.0):
        if agg not in ("mean", "median"):
            raise ValueError("agg must be 'mean' or 'median'")
        self.k, self.agg, self.exclude = k, agg, exclude_minutes
        self.name = f"k-NN (k={k}, {agg})"

    def fit(self, d: Dataset):
        self._fit_scale(d.X)
        self.Xs, self.Y, self.t = self._scale(d.X), d.Y, d.t
        return self

    def neighbours(self, d: Dataset, chunk: int = 512) -> np.ndarray:
        """Indices (into the fitted data) of the k nearest samples for each query."""
        Q = self._scale(d.X)
        sq_train = (self.Xs ** 2).sum(axis=1)
        out = np.empty((len(Q), self.k), dtype=int)
        for s in range(0, len(Q), chunk):
            q = Q[s:s + chunk]
            dist2 = (q ** 2).sum(axis=1)[:, None] + sq_train[None, :] - 2 * q @ self.Xs.T
            if self.exclude > 0:
                dist2[np.abs(d.t[s:s + chunk, None] - self.t[None, :]) < self.exclude] = np.inf
            idx = np.argpartition(dist2, self.k, axis=1)[:, :self.k]
            order = np.argsort(np.take_along_axis(dist2, idx, axis=1), axis=1)
            out[s:s + chunk] = np.take_along_axis(idx, order, axis=1)
        return out

    def predict(self, d: Dataset) -> np.ndarray:
        Yn = self.Y[self.neighbours(d)]                       # (queries, k, horizons)
        return np.median(Yn, axis=1) if self.agg == "median" else Yn.mean(axis=1)


class Shrunk:
    """lambda_h * inner model's change, one lambda per horizon (0 = no change, 1 = inner model)."""
    def __init__(self, inner, lambdas):
        self.inner, self.lambdas = inner, np.asarray(lambdas, float)
        self.name = f"Shrunk {inner.name}, lambda={'/'.join(f'{v:g}' for v in self.lambdas)}"

    def fit(self, d: Dataset):
        self.inner.fit(d)
        return self

    def predict(self, d: Dataset) -> np.ndarray:
        return self.inner.predict(d) * self.lambdas[None, :]


LAMBDA_GRID = (0.0, 0.25, 0.5, 0.75, 1.0)


def tune_lambdas(inner_pred: np.ndarray, d: Dataset, grid=LAMBDA_GRID) -> list[float]:
    """Per horizon, the lambda with the lowest MAE on this (validation) data."""
    true = d.level[:, None] + d.Y
    best = []
    for j in range(d.Y.shape[1]):
        errs = [np.abs(np.clip(d.level + lam * inner_pred[:, j], LEVEL_MIN, LEVEL_MAX) - true[:, j]).mean()
                for lam in grid]
        best.append(float(grid[int(np.argmin(errs))]))
    return best


class Ridge(_Scaled):
    """Linear regression with L2 penalty: w = (X'X + a I)^-1 X'Y on standardised X."""
    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha
        self.name = f"Ridge regression (alpha={alpha:g})"

    def fit(self, d: Dataset):
        self._fit_scale(d.X)
        X = self._scale(d.X)
        self.y_mean = d.Y.mean(axis=0)
        A = X.T @ X + self.alpha * np.eye(X.shape[1])
        self.W = np.linalg.solve(A, X.T @ (d.Y - self.y_mean))
        return self

    def predict(self, d: Dataset) -> np.ndarray:
        return self._scale(d.X) @ self.W + self.y_mean


# ---------------------------------------------------------------- evaluation
def predicted_levels(model, d: Dataset) -> np.ndarray:
    return np.clip(d.level[:, None] + model.predict(d), LEVEL_MIN, LEVEL_MAX)


def score(model, d: Dataset, horizons=HORIZONS) -> dict:
    pred = predicted_levels(model, d)
    true = d.level[:, None] + d.Y
    err = np.abs(pred - true)
    per_h = [{"horizon_min": int(h * STEP_MIN), "mae": float(err[:, j].mean()),
              "rmse": float(math.sqrt((err[:, j] ** 2).mean())),
              "within_2cm_pct": float(100 * (err[:, j] <= WITHIN_CM).mean())}
             for j, h in enumerate(horizons)]
    return {"model": model.name, "mean_mae": float(err.mean()),
            "within_2cm_pct": float(100 * (err <= WITHIN_CM).mean()), "horizons": per_h}


def split(d: Dataset, train_days=TRAIN_DAYS, valid_days=VALID_DAYS):
    """Chronological split. Samples whose future crosses a boundary are dropped."""
    t_start = d.t.min()
    t_train_end = t_start + train_days * 1440
    t_valid_start = t_train_end - valid_days * 1440
    hmax = max(HORIZONS) * STEP_MIN
    fit_part = d.t + hmax <= t_valid_start
    valid = (d.t >= t_valid_start) & (d.t + hmax <= t_train_end)
    train = d.t + hmax <= t_train_end
    test = d.t >= t_train_end
    return subset(d, fit_part), subset(d, valid), subset(d, train), subset(d, test)


def candidates() -> list:
    models = [Persistence(), Trend(6), Trend(12), Trend(24)]
    models += [KNN(k, agg) for k in (10, 20, 40, 80, 160, 320) for agg in ("mean", "median")]
    models += [Ridge(a) for a in (0.1, 1, 10, 100)]
    return models


def select_and_test(d: Dataset, extra_models=()) -> dict:
    """
    1. Fit every candidate on the fit part, score it on validation.
    2. For every k-NN, also tune a per-horizon shrinkage lambda on validation.
    3. The best validation score wins. Every model is then refit on all training
       days and scored ONCE on the test days (reported, never used to choose).
    """
    fit_part, valid, train, test = split(d)
    results, models = [], []
    for m in list(candidates()) + list(extra_models):
        m.fit(fit_part)
        pred_v = m.predict(valid)
        models.append((m, score(m, valid)["mean_mae"]))
        if isinstance(m, KNN):
            lam = tune_lambdas(pred_v, valid)
            sm = Shrunk(KNN(m.k, m.agg), lam).fit(fit_part)
            models.append((sm, score(sm, valid)["mean_mae"]))
    for m, v in models:
        results.append({"model": m.name, "valid_mae": v, "test": score(m.fit(train), test)})
    best_i = int(np.argmin([r["valid_mae"] for r in results]))
    return {"sizes": {"fit": len(fit_part.X), "valid": len(valid.X), "train": len(train.X), "test": len(test.X)},
            "results": results, "best_model": results[best_i]["model"], "best": models[best_i][0]}


# ---------------------------------------------------------------- deployed model
def model_config(model) -> dict:
    """Small JSON description of a chosen model (saved by forecast_tables, read by the API)."""
    if isinstance(model, Shrunk):
        return {**model_config(model.inner), "lambdas": model.lambdas.tolist()}
    if isinstance(model, KNN):
        return {"type": "knn", "k": model.k, "agg": model.agg}
    if isinstance(model, Ridge):
        return {"type": "ridge", "alpha": model.alpha}
    if isinstance(model, Trend):
        return {"type": "trend", "last": model.last}
    return {"type": "persistence"}


def model_from_config(cfg: dict, exclude_minutes: float = 0.0):
    kind = cfg.get("type", "persistence")
    if kind == "knn":
        m = KNN(cfg["k"], cfg.get("agg", "median"), exclude_minutes)
    elif kind == "ridge":
        m = Ridge(cfg["alpha"])
    elif kind == "trend":
        m = Trend(cfg["last"])
    else:
        m = Persistence()
    return Shrunk(m, cfg["lambdas"]) if cfg.get("lambdas") is not None else m


# a query's own 6 h history and 6 h future must not be used as its neighbours
SELF_EXCLUDE_MIN = (HISTORY + max(HORIZONS)) * STEP_MIN


def forecast_at(time, level, at: float, model, t0_minute_of_day: float = 0.0, low_level: float | None = None,
                clock_fn=None) -> dict:
    """
    Forecast from the last 6 h of readings up to time `at` (minutes).
    model: already fitted (e.g. on the whole data set with SELF_EXCLUDE_MIN).
    Also returns the actual later readings when the data has them (replay),
    and the time the forecast curve first falls below `low_level` (Bisection).
    """
    from .root_finding import find_crossing_times
    clock_fn = clock_fn or (lambda m: None)
    t = np.asarray(time, float)
    y = np.asarray(level, float)
    for ts, ys in split_segments(t, y, STEP_MIN):
        if ts[0] <= at <= ts[-1] + STEP_MIN:
            i = int(np.searchsorted(ts, at, side="right")) - 1
            if i < HISTORY - 1:
                raise ValueError("need 6 hours of readings without a gap before this time")
            hist = ys[i - HISTORY + 1:i + 1]
            q = Dataset(features(hist, ts[i], t0_minute_of_day)[None, :], np.zeros((1, len(HORIZONS))),
                        np.array([ts[i]]), np.array([ys[i]]), hist[None, -TREND_WINDOW:])
            pred = predicted_levels(model, q)[0]
            points = []
            for h, p in zip(HORIZONS, pred):
                j = i + h
                points.append({"horizon_min": int(h * STEP_MIN), "time_min": float(ts[i] + h * STEP_MIN),
                               "clock": clock_fn(ts[i] + h * STEP_MIN), "predicted_cm": float(p),
                               "actual_cm": float(ys[j]) if j < len(ys) else None})
            out = {"from_min": float(ts[i]), "from_clock": clock_fn(ts[i]), "current_cm": float(ys[i]),
                   "model": model.name, "forecast": points}
            if low_level is not None:
                curve_t = [ts[i]] + [p["time_min"] for p in points]
                curve_y = [ys[i]] + [p["predicted_cm"] for p in points]
                falls = [c for c in find_crossing_times(curve_t, curve_y, low_level, "bisection")
                         if c["direction"] == "falling"]
                when = falls[0]["bisection"]["root"] if falls else None
                out["low_alert"] = {"low_level_cm": low_level, "expected_min": when,
                                    "expected_clock": clock_fn(when) if when is not None else None,
                                    "already_low": bool(ys[i] <= low_level)}
            return out
    raise ValueError("no readings at that time (outside the data or in a long gap)")
