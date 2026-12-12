"""Checks for the API protections in backend/security.py and the input limits on the routes."""

from fastapi.testclient import TestClient

from backend import security
from backend.main import app

client = TestClient(app)
FRONT_END = "https://aqua-guard-7be7.vercel.app"


def test_security_headers():
    r = client.get("/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "max-age" in r.headers["Strict-Transport-Security"]
    assert r.headers["Content-Security-Policy"].startswith("default-src 'none'")
    # Swagger docs load scripts from a CDN, so they must not get the strict policy
    assert "Content-Security-Policy" not in client.get("/docs").headers


def test_cors_only_our_front_end():
    ok = client.get("/health", headers={"Origin": FRONT_END})
    assert ok.headers.get("access-control-allow-origin") == FRONT_END
    other = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in other.headers


def test_body_too_large():
    r = client.post("/integrate", content=b"x", headers={"Content-Type": "application/json",
                                                          "Content-Length": str(security.MAX_BODY_BYTES + 1)})
    assert r.status_code == 413


def test_input_limits():
    assert client.get("/simulate?step=0.0001").status_code == 422
    assert client.get("/simulate?duration=1000000").status_code == 422
    assert client.get("/root/simulated?tol=1e-300").status_code == 422
    big = list(range(51))
    assert client.post("/interpolate", json={"x_points": big, "y_points": big, "x": [1]}).status_code == 422
    pumps = [{"start": 0, "end": 10, "rate": 1}] * 21
    assert client.post("/scenario", json={"pumps": pumps}).status_code == 422


def test_rate_limit(monkeypatch):
    monkeypatch.setattr(security, "RATE_LIMIT", 3)
    monkeypatch.setattr(security, "_hits", type(security._hits)(security._hits.default_factory))
    ip = {"X-Forwarded-For": "203.0.113.7"}
    codes = [client.get("/forecast/models", headers=ip).status_code for _ in range(4)]
    assert codes[:3] == [200, 200, 200] and codes[3] == 429
    # another visitor is not blocked
    assert client.get("/forecast/models", headers={"X-Forwarded-For": "203.0.113.8"}).status_code == 200
