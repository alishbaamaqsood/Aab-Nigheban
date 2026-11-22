"""
FastAPI endpoints for Back End I: real data and interpolation.
AI forecast (k-NN): /forecast, /forecast/models.
"""

import json
import os
from datetime import datetime
from functools import lru_cache
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .interpolation import newton_forward, lagrange, forward_differences, interpolate_at
from .real_data import load_cleaned_csv, read_start_time, split_segments, clock

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DATA_FILE = os.path.join(DATA_DIR, "tank1_clean.csv")
TABLES_JSON = os.path.join(DATA_DIR, "interpolation_tables.json")

router = APIRouter(tags=["Back End I - Real Data, Interpolation"])


class InterpolateRequest(BaseModel):
    x_points: list[float] = Field(..., description="known times (equally spaced for Newton's Forward)")
    y_points: list[float] = Field(..., description="known levels")
    x: list[float] = Field(..., description="times to estimate")
    method: Literal["newton_forward", "lagrange", "both"] = "both"


def _bad_request(e: Exception):
    raise HTTPException(status_code=400, detail=str(e))


@router.post("/interpolate")
def post_interpolate(req: InterpolateRequest):
    """Interpolate any points. Newton's Forward also returns its difference table."""
    out = {"x": req.x}
    try:
        if req.method in ("newton_forward", "both"):
            out["newton_forward"] = [float(v) for v in newton_forward(req.x_points, req.y_points, req.x)]
            out["difference_table"] = forward_differences(req.y_points)
        if req.method in ("lagrange", "both"):
            out["lagrange"] = [float(v) for v in lagrange(req.x_points, req.y_points, req.x)]
    except ValueError as e:
        _bad_request(e)
    return out


@lru_cache(maxsize=1)
def _data():
    if not os.path.exists(DATA_FILE):
        return None
    t, y = load_cleaned_csv(DATA_FILE)
    return t, y, read_start_time(DATA_FILE)


@router.get("/interpolate/level")
def get_level_at(at: str, method: Literal["newton_forward", "lagrange"] = "lagrange", n_points: int = 4):
    """
    Tank 1 water level at any moment, e.g. at=2018-02-17 09:25:00 (or minutes since the start).
    Uses the n readings nearest that moment, from the same continuous piece of data.
    """
    data = _data()
    if data is None:
        raise HTTPException(status_code=404, detail="data/tank1_clean.csv not found")
    t, y, t0 = data
    try:
        x = float(at)
    except ValueError:
        try:
            x = (datetime.fromisoformat(at) - t0).total_seconds() / 60
        except (ValueError, TypeError):
            _bad_request(ValueError("at must be minutes or a date-time like 2018-02-17 09:25:00"))
    for ts, ys in split_segments(t, y):
        if ts[0] <= x <= ts[-1]:
            if not 2 <= n_points <= len(ts):
                _bad_request(ValueError(f"n_points must be between 2 and {len(ts)}"))
            return {"at_min": x, "at_clock": clock(t0, x), "method": method, "n_points": n_points,
                    "level_cm": interpolate_at(ts, ys, x, method, n_points)}
    raise HTTPException(status_code=404, detail="no readings around that time (outside the data or in a long gap)")


@router.get("/interpolate/error-tables")
def get_interpolation_tables():
    """
    Error tables: simulator, gap size, number of points, worked example.
    Pre-computed (they take ~1 min) by: python -m backend.interpolation_tables
    """
    if not os.path.exists(TABLES_JSON):
        raise HTTPException(status_code=404,
                            detail="tables not generated yet: run python -m backend.interpolation_tables")
    with open(TABLES_JSON, encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------- AI forecast
MODEL_JSON = os.path.join(DATA_DIR, "forecast_model.json")


MODEL_PKL = os.path.join(os.path.dirname(DATA_DIR), "models", "knn_forecast.pkl")


@lru_cache(maxsize=1)
def _forecaster():
    """
    Trained model from models/knn_forecast.pkl (made by: python -m backend.train_model).
    Without that file, the chosen settings in data/forecast_model.json are fitted here instead.
    """
    from .ai_forecast import build_dataset, model_from_config, SELF_EXCLUDE_MIN
    data = _data()
    if data is None:
        return None
    if os.path.exists(MODEL_PKL):
        from .train_model import load_model
        bundle = load_model(MODEL_PKL)
        return bundle["model"], bundle["t0_minute_of_day"], bundle
    if not os.path.exists(MODEL_JSON):
        return None
    t, y, t0 = data
    with open(MODEL_JSON, encoding="utf-8") as fh:
        info = json.load(fh)
    offset = t0.hour * 60 + t0.minute if t0 else 0.0
    model = model_from_config(info["chosen_config"], exclude_minutes=SELF_EXCLUDE_MIN)
    model.fit(build_dataset(t, y, t0_minute_of_day=offset))
    return model, offset, info


@router.get("/forecast")
def get_forecast(at: str, low: float = 14.7):
    """
    AI forecast of the Tank 1 level 30 min, 1 h, 2 h, 3 h and 6 h after `at`
    (e.g. at=2018-03-20 08:00:00, or minutes since the start), using the 6 h before it.
    Also: when the forecast says the tank will fall below `low` cm (Bisection on the
    forecast curve), and the actual later readings for comparison (dataset replay).
    """
    from .ai_forecast import forecast_at
    f = _forecaster()
    if f is None:
        raise HTTPException(status_code=404,
                            detail="model not ready: run python -m backend.train_model (needs data/tank1_clean.csv)")
    model, offset, _ = f
    t, y, t0 = _data()
    try:
        x = float(at)
    except ValueError:
        try:
            x = (datetime.fromisoformat(at) - t0).total_seconds() / 60
        except (ValueError, TypeError):
            _bad_request(ValueError("at must be minutes or a date-time like 2018-03-20 08:00:00"))
    try:
        return forecast_at(t, y, x, model, offset, low, clock_fn=lambda m: clock(t0, m))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/forecast/models")
def get_forecast_models():
    """Model comparison (validation + test errors of every model) and the chosen model."""
    if not os.path.exists(MODEL_JSON):
        raise HTTPException(status_code=404, detail="run python -m backend.forecast_tables first")
    with open(MODEL_JSON, encoding="utf-8") as fh:
        return json.load(fh)
