"""
Vercel entry point for the AquaGuard API.

Vercel runs Python files in api/ as serverless functions; vercel.json sends every
request here, and this file hands it to the FastAPI app in backend/main.py.
Run locally as before:  python -m uvicorn backend.main:app --port 8000
"""

import os
import sys

# make the project root importable (backend/, data/, models/ sit next to api/)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.main import app  # noqa: E402  (FastAPI app, picked up by Vercel)
