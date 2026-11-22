import pytest
from fastapi.testclient import TestClient

from backend.simulator import simulate
from backend.main import app

client = TestClient(app)


def test_api_simulate_and_tables():
    assert client.get("/health").json() == {"status": "ok"}
    assert len(client.get("/simulate?step=60").json()["time"]) == 25
    assert set(client.get("/error-tables").json()) == {
        "integration_volume_change", "integration_average_volume", "root_finding", "root_finding_tolerance"}
    assert client.get("/root/simulated").status_code == 200
    assert client.get("/integrate/simulated").status_code == 200


def test_api_integrate():
    r = client.post("/integrate", json={"time": [0, 1, 2, 3, 4], "values": [0, 1, 8, 27, 64]})
    body = r.json()
    assert body["simpson13"] == pytest.approx(64.0)
    assert body["trapezoidal"] == pytest.approx(68.0)
    bad = client.post("/integrate", json={"time": [0, 1, 3], "values": [1, 2, 3]})
    assert bad.status_code == 400


def test_api_root():
    d = simulate(1440, 5)
    r = client.post("/root", json={"time": d["time"], "level": d["level"], "target": 800, "start_hour": 0})
    body = r.json()
    assert body["count"] == 2
    assert body["crossings"][0]["bisection"]["clock"] == "09:13"
