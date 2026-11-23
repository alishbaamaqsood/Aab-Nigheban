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


def test_api_real_data_uses_csv(tmp_path, monkeypatch):
    import backend.routes_backend2 as r
    (tmp_path / "tank1_clean.csv").write_text(
        "time,level,timestamp\n" + "\n".join(f"{t},{40 + t / 10},2018-02-14 00:00:00" for t in range(0, 400, 5)))
    monkeypatch.setattr(r, "DATA_DIR", str(tmp_path))
    r._real_data.cache_clear()
    body = client.get("/real-data?full=60.3&low=14.7").json()
    r._real_data.cache_clear()
    assert body["source"] == "tank1_clean.csv"
    assert len(body["fill_events"]) == 1
    assert body["fill_events"][0]["bisection"]["time_min"] == pytest.approx(203.0, abs=1e-4)
    assert "history" not in body["fill_events"][0]["bisection"]


def test_api_root():
    d = simulate(1440, 5)
    r = client.post("/root", json={"time": d["time"], "level": d["level"], "target": 800, "start_hour": 0})
    body = r.json()
    assert body["count"] == 2
    assert body["crossings"][0]["bisection"]["clock"] == "09:13"


def test_root_redirects_to_docs():
    r = client.get("/", follow_redirects=False)
    assert r.status_code in (302, 307) and r.headers["location"] == "/docs"
