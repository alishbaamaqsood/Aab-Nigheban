"""
Basic protection for the public API (added after the project demo).

What it does:
1. Security headers  - tell browsers not to sniff content types, not to show the API inside
                       another site's frame, and to always use HTTPS.
2. Request size limit - refuses bodies larger than MAX_BODY_BYTES (stops huge uploads).
3. Rate limit         - at most RATE_LIMIT requests per minute from one IP address
                       (stops one client from flooding the server).
4. Safe errors        - an unexpected error returns "Internal server error" without the
                       Python traceback, so attackers learn nothing about the code.

CORS (which websites may call the API from a browser) is set in backend/main.py.
The rate limit lives in memory, so on Vercel each running copy of the server counts on its
own: it is a first line of defence. Vercel's own Firewall protects the whole deployment.

Settings can be changed with environment variables (Vercel > Project > Settings > Environment Variables):
    RATE_LIMIT      requests per minute per IP   (default 120, 0 = off)
    MAX_BODY_BYTES  largest request body allowed (default 1 MB)
"""

import logging
import os
import time
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

log = logging.getLogger("aab_nigheban.security")

RATE_LIMIT = int(os.getenv("RATE_LIMIT", "120"))          # requests per window per IP
RATE_WINDOW = 60.0                                        # seconds
MAX_BODY_BYTES = int(os.getenv("MAX_BODY_BYTES", str(1024 * 1024)))

# pages that load Swagger UI from a CDN, so they get a looser Content-Security-Policy
DOCS_PATHS = ("/docs", "/redoc", "/openapi.json")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}
API_CSP = "default-src 'none'; frame-ancestors 'none'"     # JSON responses never load anything

_hits: dict[str, deque] = defaultdict(deque)


def client_ip(request: Request) -> str:
    """Caller's IP. Vercel puts the real address first in X-Forwarded-For."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _rate_limited(ip: str, now: float) -> bool:
    if RATE_LIMIT <= 0:
        return False
    q = _hits[ip]
    while q and now - q[0] > RATE_WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        return True
    q.append(now)
    if len(_hits) > 10_000:                     # forget idle IPs so memory stays small
        for key in [k for k, v in _hits.items() if not v or now - v[-1] > RATE_WINDOW]:
            del _hits[key]
    return False


def add_security(app: FastAPI) -> None:
    """Attach the middleware and the safe error handler to the app."""

    @app.middleware("http")
    async def security_middleware(request: Request, call_next):
        # request size
        length = request.headers.get("content-length")
        if length is not None:
            try:
                too_big = int(length) > MAX_BODY_BYTES
            except ValueError:
                return JSONResponse({"detail": "invalid Content-Length"}, status_code=400)
            if too_big:
                return JSONResponse({"detail": "request body too large"}, status_code=413)

        # rate limit (CORS preflight and health checks are not counted)
        if request.method != "OPTIONS" and request.url.path != "/health":
            if _rate_limited(client_ip(request), time.monotonic()):
                return JSONResponse({"detail": "too many requests, please slow down"},
                                    status_code=429, headers={"Retry-After": str(int(RATE_WINDOW))})

        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        if not request.url.path.startswith(DOCS_PATHS):
            response.headers.setdefault("Content-Security-Policy", API_CSP)
        return response

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        log.exception("unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse({"detail": "Internal server error"}, status_code=500)
