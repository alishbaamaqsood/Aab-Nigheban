"""
FastAPI endpoints for Back End I: real data and interpolation.
(/forecast for k-NN is added here later.)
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
