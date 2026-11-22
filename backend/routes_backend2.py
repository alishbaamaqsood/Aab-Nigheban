"""
FastAPI endpoints for Back End II (Alishba): simulation, integration, root finding.

Mounted in backend/main.py. Fiza adds her router (/interpolate, /forecast)
the same way, so the two parts never edit the same file.
"""

import os
from functools import lru_cache
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .simulator import TankModel, DEFAULT_MODEL, simulate
from .integration import trapezoidal, simpson_13_any, average_level
from .root_finding import find_crossing_times, format_time
from .error_tables import (integration_error_table, average_level_error_table,
                           root_error_table, tolerance_table, all_tables)
from .real_data import load_cleaned_csv, read_start_time, analyse, daily_averages

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
# Fiza's official cleaned file is used when present, otherwise the quick test-clean
REAL_DATA_FILES = ("tank1_clean.csv", "test_tank1_5min.csv")

router = APIRouter(tags=["Back End II - Simulation, Integration, Root Finding"])


# ---------------------------------------------------------------- schemas
class IntegrateRequest(BaseModel):
    time: list[float] = Field(..., description="minutes, equally spaced")
    values: list[float] = Field(..., description="net flow (L/min) or level")
    method: Literal["trapezoidal", "simpson13", "both"] = "both"
    quantity: Literal["total", "average"] = "total"


class RootRequest(BaseModel):
    time: list[float] = Field(..., description="minutes")
    level: list[float]
    target: float = Field(..., description="level that counts as full (or low)")
    method: Literal["bisection", "newton_raphson", "both"] = "both"
    tol: float = Field(1e-6, gt=0)
    start_hour: int = Field(0, ge=0, le=23, description="clock hour of time = 0")


def _bad_request(e: Exception):
    raise HTTPException(status_code=400, detail=str(e))


# ---------------------------------------------------------------- simulator
@router.get("/simulate")
def get_simulation(duration: float = 1440, step: float = 5):
    """Synthetic tank readings (time, net_flow, level, percent) for graphs/animation."""
    try:
        return simulate(duration, step)
    except ValueError as e:
        _bad_request(e)


# ---------------------------------------------------------------- integration
@router.post("/integrate")
def post_integrate(req: IntegrateRequest):
    """Integrate any readings. total = integral, average = integral / time span."""
    if len(req.time) != len(req.values):
        _bad_request(ValueError("time and values must have the same length"))
    out = {"quantity": req.quantity, "n_intervals": len(req.time) - 1}
    try:
        if req.method in ("trapezoidal", "both"):
            out["trapezoidal"] = (average_level(req.time, req.values, "trapezoidal") if req.quantity == "average"
                                  else trapezoidal(req.values, x=req.time))
        if req.method in ("simpson13", "both"):
            if req.quantity == "average":
                out["simpson13"] = average_level(req.time, req.values, "simpson13")
                out["simpson_last_interval_trapezoidal"] = (len(req.time) - 1) % 2 == 1
            else:
                out["simpson13"], out["simpson_last_interval_trapezoidal"] = simpson_13_any(req.values, x=req.time)
    except ValueError as e:
        _bad_request(e)
    return out


@router.get("/integrate/simulated")
def get_integrate_simulated():
    """Error tables for Trapezoidal vs Simpson's 1/3 on the simulator (exact answer known)."""
    return {"volume_change": integration_error_table(DEFAULT_MODEL),
            "average_volume": average_level_error_table(DEFAULT_MODEL)}


# ---------------------------------------------------------------- root finding
@router.post("/root")
def post_root(req: RootRequest):
    """IVT check + Bisection / Newton-Raphson: every time the level crosses `target`."""
    try:
        crossings = find_crossing_times(req.time, req.level, req.target, req.method, req.tol)
    except ValueError as e:
        _bad_request(e)
    for c in crossings:
        for m in ("bisection", "newton_raphson"):
            if m in c and c[m]["root"] is not None:
                c[m]["clock"] = format_time(c[m]["root"], req.start_hour)
    return {"target": req.target, "count": len(crossings), "crossings": crossings}


@router.get("/root/simulated")
def get_root_simulated(tol: float = 1e-6):
    """Exact vs Bisection vs Newton-Raphson on the simulator (full and low thresholds)."""
    if tol <= 0:
        _bad_request(ValueError("tol must be positive"))
    return {"crossings": root_error_table(DEFAULT_MODEL, tol=tol),
            "tolerance_sweep": tolerance_table(DEFAULT_MODEL)}


# ---------------------------------------------------------------- all tables
@router.get("/error-tables")
def get_error_tables():
    """Every Back End II error table in one response (for the report page)."""
    return all_tables(DEFAULT_MODEL)


# ---------------------------------------------------------------- real data
@lru_cache(maxsize=1)
def _real_data():
    for name in REAL_DATA_FILES:
        path = os.path.join(DATA_DIR, name)
        if os.path.exists(path):
            t, y = load_cleaned_csv(path)
            return name, t, y, read_start_time(path)
    return None


@router.get("/real-data")
def get_real_data(full: float = 60.3, low: float = 14.7, include_readings: bool = False):
    """
    Back End II results on the cleaned Tank 1 data: overall + daily average level
    (both integration rules) and every full / low event (Bisection vs Newton-Raphson).
    Thresholds sit between the sensor's 1-cm steps so a crossing time is well defined.
    """
    loaded = _real_data()
    if loaded is None:
        raise HTTPException(status_code=404, detail=f"no cleaned data file in data/ ({', '.join(REAL_DATA_FILES)})")
    name, t, y, t0 = loaded
    result = analyse(t, y, full, low, t0=t0)
    for key in ("fill_events", "low_events"):
        for ev in result[key]:              # history is long; the dashboard needs results only
            ev["bisection"].pop("history", None)
            ev["newton_raphson"].pop("history", None)
    out = {"source": name, "start": t0.isoformat() if t0 else None, **result,
           "daily_average": daily_averages(t, y, t0)}
    if include_readings:
        out["readings"] = {"time": t, "level": y}
    return out
