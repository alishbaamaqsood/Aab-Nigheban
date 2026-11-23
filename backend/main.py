"""
AquaGuard FastAPI app (shared back end).

Run locally:  uvicorn backend.main:app --reload
Docs:         http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from .routes_backend1 import router as backend1_router
from .routes_backend2 import router as backend2_router

app = FastAPI(title="AquaGuard API", version="0.1.0")

# React dev server / Vercel front end
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(backend1_router)          # /interpolate..., /forecast, /forecast/models
app.include_router(backend2_router)          # /simulate, /integrate, /root, /error-tables, /real-data


@app.get("/", include_in_schema=False)
def root():
    """Opening the API address in a browser shows the interactive docs."""
    return RedirectResponse(url="/docs")


@app.get("/health")
def health():
    return {"status": "ok"}
