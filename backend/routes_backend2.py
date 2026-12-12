"""
FastAPI endpoints for Back End II: simulation, integration, root finding.

Mounted in backend/main.py. Back End I has its own router (/interpolate, /forecast)
the same way, so the two parts never edit the same file.
"""

import os
from functools import lru_cache
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .simulator import TankModel, DEFAULT_MODEL, simulate
from .integration import trapezoidal, simpson_13_any, average_level
from .root_finding import find_crossing_times, format_time
from .error_tables import (integration_error_table, average_level_error_table,
                           root_error_table, tolerance_table, all_tables)
from .real_data import (load_cleaned_csv, read_start_time, analyse, daily_averages, daily_flows,
                        OVERFLOW_LEVEL, EMPTY_LEVEL)
from .scenario import Scenario, run as run_scenario, error_table as scenario_error_table

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
# cleaned Tank 1 data, made by backend/data_cleaning.py
REAL_DATA_FILES = ("tank1_clean.csv",)

router = APIRouter(tags=["Back End II - Simulation, Integration, Root Finding"])

# input limits, so one request cannot keep the server busy
MAX_POINTS = 20_000     # readings in one request (a day at 5-min steps is 289)
MAX_ITEMS = 20          # pump windows / usage peaks
MIN_TOL = 1e-12         # tighter than float precision is pointless


# ---------------------------------------------------------------- schemas
class IntegrateRequest(BaseModel):
    time: list[float] = Field(..., max_length=MAX_POINTS, description="minutes, equally spaced")
    values: list[float] = Field(..., max_length=MAX_POINTS, description="net flow (L/min) or level")
    method: Literal["trapezoidal", "simpson13", "both"] = "both"
    quantity: Literal["total", "average"] = "total"


class RootRequest(BaseModel):
    time: list[float] = Field(..., max_length=MAX_POINTS, description="minutes")
    level: list[float] = Field(..., max_length=MAX_POINTS)
    target: float = Field(..., description="level that counts as full (or low)")
    method: Literal["bisection", "newton_raphson", "both"] = "both"
    tol: float = Field(1e-6, ge=MIN_TOL)
    start_hour: int = Field(0, ge=0, le=23, description="clock hour of time = 0")


class PumpWindowIn(BaseModel):
    start: float = Field(..., ge=0, le=1440, description="pump on, minutes from midnight (e.g. 330 = 05:30)")
    end: float = Field(..., ge=0, le=1440, description="pump off, minutes from midnight")
    rate: float = Field(..., ge=0, description="inflow while on, L/min")


class UsagePeakIn(BaseModel):
    center: float = Field(..., ge=0, le=1440, description="busiest time, minutes from midnight")
    height: float = Field(..., ge=0, description="extra outflow at the peak, L/min")
    width: float = Field(..., gt=0, description="how long the peak lasts (std. deviation, minutes)")


class ScenarioRequest(BaseModel):
    capacity: float = Field(1000, gt=0, description="tank size, litres")
    initial: float = Field(400, ge=0, description="water at 00:00, litres")
    pumps: list[PumpWindowIn] = Field(max_length=MAX_ITEMS, default_factory=lambda: [PumpWindowIn(start=330, end=390, rate=25),
                                                              PumpWindowIn(start=1080, end=1110, rate=12)])
    base_use: float = Field(0.3, ge=0, description="outflow all day, L/min")
    peaks: list[UsagePeakIn] = Field(max_length=MAX_ITEMS, default_factory=lambda: [UsagePeakIn(center=450, height=6, width=45),
                                                             UsagePeakIn(center=1230, height=4, width=60)])
    duration: float = Field(1440, gt=0, le=10080, description="minutes to simulate (max 7 days)")
    step: float = Field(5, ge=0.5, le=60, description="integration step, minutes")


def _bad_request(e: Exception):
    raise HTTPException(status_code=400, detail=str(e))


# ---------------------------------------------------------------- simulator
@router.get("/simulate")
def get_simulation(duration: float = Query(1440, gt=0, le=10080), step: float = Query(5, ge=0.1, le=60)):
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
def get_root_simulated(tol: float = Query(1e-6, ge=MIN_TOL)):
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


def _strip_history(events):
    for ev in events:                       # history is long; the dashboard needs results only
        ev["bisection"].pop("history", None)
        ev["newton_raphson"].pop("history", None)
    return events


@router.get("/real-data")
def get_real_data(full: float = 60.3, low: float = 14.7, overflow: float = OVERFLOW_LEVEL,
                  empty: float = EMPTY_LEVEL, include_readings: bool = False):
    """
    Back End II results on the cleaned Tank 1 data:
    - overall + daily average level (both integration rules)
    - every full / low alert event and every overflow (brim) / empty event (Bisection vs Newton-Raphson)
    - daily inflow and outflow read from the level (dh/dt, Trapezoidal)
    Thresholds sit between the sensor's steps so a crossing time is well defined.
    """
    loaded = _real_data()
    if loaded is None:
        raise HTTPException(status_code=404, detail=f"no cleaned data file in data/ ({', '.join(REAL_DATA_FILES)})")
    name, t, y, t0 = loaded
    result = analyse(t, y, full, low, t0=t0)
    _strip_history(result["fill_events"])
    _strip_history(result["low_events"])
    brim = analyse(t, y, overflow, empty, t0=t0)
    out = {"source": name, "start": t0.isoformat() if t0 else None, **result,
           "overflow_level": overflow, "overflow_events": _strip_history(brim["fill_events"]),
           "empty_level": empty, "empty_events": _strip_history(brim["low_events"]),
           "daily_average": daily_averages(t, y, t0),
           "daily_flows": daily_flows(t, y, t0)}
    if include_readings:
        out["readings"] = {"time": t, "level": y}
    return out


# ---------------------------------------------------------------- inflow / outflow scenario
@router.post("/scenario")
def post_scenario(req: ScenarioRequest):
    """
    The project problem: from inflow (pump) and outflow (household use) rates, estimate the level
    (Trapezoidal & Simpson's 1/3 vs exact) and find when the tank overflows or runs empty
    (IVT + Bisection & Newton-Raphson). Returns the level curves, every event and a summary.
    """
    try:
        sc = Scenario(capacity=req.capacity, initial=req.initial,
                      pumps=[p.model_dump() for p in req.pumps], base_use=req.base_use,
                      peaks=[k.model_dump() for k in req.peaks])
        return run_scenario(sc, req.duration, req.step)
    except ValueError as e:
        _bad_request(e)


@router.get("/scenario/default")
def get_default_scenario():
    """A ready example (morning pump overfills the tank, the tank runs dry at night)."""
    return run_scenario(Scenario())


@router.get("/scenario/error-table")
def get_scenario_error_table():
    """Largest level error of Trapezoidal vs Simpson's 1/3 for step sizes 60 to 1 min (default scenario)."""
    return scenario_error_table()
