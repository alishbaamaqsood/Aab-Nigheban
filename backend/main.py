"""
AquaGuard FastAPI app (shared back end).

Run locally:  uvicorn backend.main:app --reload
Docs:         http://127.0.0.1:8000/docs
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from .routes_backend1 import router as backend1_router
from .routes_backend2 import router as backend2_router
from .security import add_security

app = FastAPI(title="AquaGuard API", version="0.1.0")

# Only our own front end (and local dev servers) may call the API from a browser.
# Add more with the ALLOWED_ORIGINS environment variable (comma-separated).
DEFAULT_ORIGINS = (
    "https://aab-nigheban.vercel.app,"
    "https://aqua-guard-7be7.vercel.app,"
    "http://localhost:8443,http://127.0.0.1:8443,"
    "http://localhost:5173,http://127.0.0.1:5173"
)
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", DEFAULT_ORIGINS).split(",") if o.strip()]

# middleware added last runs first: CORS wraps security, so even 429 / 413 replies carry CORS headers
add_security(app)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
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
