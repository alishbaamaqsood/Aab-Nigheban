import os

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.ai_forecast import (build_dataset, split, KNN, Shrunk, Persistence, Trend, Ridge, score,
                                 tune_lambdas, model_config, model_from_config, forecast_at, select_and_test,
                                 HISTORY, HORIZONS, SELF_EXCLUDE_MIN)
from backend.main import app


def daily_tank(days=45, step=5.0):
    """Synthetic tank: slow daily drain pattern, refilled every 3 days."""
    t = np.arange(0, days * 1440, step)
    use = 0.004 + 0.003 * np.sin(2 * np.pi * t / 1440)          # cm per minute
    y, level = [], 60.0
    for ti, u in zip(t, use):
        if ti % (3 * 1440) < step:
            level = 60.0
        level = max(level - u * step, 0.0)
        y.append(round(level, 1))
    return t, np.array(y)


def test_dataset_shapes_and_targets():
    t, y = daily_tank(5)
    d = build_dataset(t, y)
    assert d.X.shape[1] == 7 and d.Y.shape[1] == len(HORIZONS)
    i = 10
    k = int(d.t[i] / 5)
    assert d.Y[i, 0] == pytest.approx(y[k + HORIZONS[0]] - y[k])
    assert d.level[i] == y[k]


def test_gap_breaks_windows():
    t = np.concatenate([np.arange(0, 1500, 5.0), np.arange(2000, 3500, 5.0)])
    y = np.linspace(50, 40, len(t))
    d = build_dataset(t, y)
    assert len(d.t) > 0
    # no window/future may span the 1500 -> 2000 gap
    assert not ((d.t > 1500 - 5 * max(HORIZONS)) & (d.t < 2000 + 5 * (HISTORY - 1))).any()


def test_split_is_chronological():
    t, y = daily_tank(45)
    fit_part, valid, train, test = split(build_dataset(t, y))
    assert fit_part.t.max() < valid.t.min() and train.t.max() < test.t.min()
    assert train.t.max() + 5 * max(HORIZONS) <= test.t.min()


def test_knn_median_and_mean():
    t, y = daily_tank(10)
    d = build_dataset(t, y)
    m = KNN(5, "median").fit(d)
    nb = m.neighbours(d)
    assert np.allclose(d.X[nb[:, 0]], d.X)                          # nearest is at distance 0 (itself or a twin)
    assert np.allclose(m.predict(d), np.median(d.Y[nb], axis=1))
    assert np.allclose(KNN(5, "mean").fit(d).predict(d), d.Y[nb].mean(axis=1))
    # with self-exclusion it can no longer see its own future
    ex = KNN(5, "median", SELF_EXCLUDE_MIN).fit(d)
    far = np.abs(d.t[ex.neighbours(d)] - d.t[:, None])
    assert (far >= SELF_EXCLUDE_MIN).all()


def test_tune_lambdas_and_shrunk():
    t, y = daily_tank(10)
    d = build_dataset(t, y)
    assert tune_lambdas(np.zeros_like(d.Y), d) == [0.0] * len(HORIZONS)
    assert tune_lambdas(d.Y, d) == [1.0] * len(HORIZONS)           # perfect predictions -> lambda 1
    s = Shrunk(Persistence(), [0.5] * 5).fit(d)
    assert np.allclose(s.predict(d), 0)


def test_models_beat_or_match_baseline_on_regular_data():
    t, y = daily_tank(45)
    r = select_and_test(build_dataset(t, y))
    base = next(x for x in r["results"] if x["model"].startswith("Naive forecast"))
    best = next(x for x in r["results"] if x["model"] == r["best_model"])
    assert best["valid_mae"] <= base["valid_mae"]


def test_config_round_trip():
    for m in (Persistence(), Trend(12), Ridge(10), KNN(40, "mean"), Shrunk(KNN(320, "median"), [0, 1, 1, 1, 1])):
        assert model_from_config(model_config(m)).name == m.name


def test_forecast_at_and_low_alert():
    t = np.arange(0, 2000, 5.0)
    y = 40 - 0.01 * t                                              # steady drain, 1 cm per 100 min
    m = Trend(12).fit(build_dataset(t, y))
    out = forecast_at(t, y, 800.0, m, low_level=30.0)
    assert out["current_cm"] == pytest.approx(32.0)
    assert out["forecast"][1]["predicted_cm"] == pytest.approx(31.4)    # 60 min later
    assert out["forecast"][1]["actual_cm"] == pytest.approx(31.4)
    assert out["low_alert"]["expected_min"] == pytest.approx(1000.0, abs=1e-4)
    with pytest.raises(ValueError):
        forecast_at(t, y, 100.0, m)                                # less than 6 h of history


@pytest.mark.skipif(not os.path.exists("data/forecast_model.json"), reason="model not generated")
def test_api_forecast_on_real_data():
    c = TestClient(app)
    r = c.get("/forecast", params={"at": "2018-03-24 03:00:00"})
    assert r.status_code == 200
    body = r.json()
    assert len(body["forecast"]) == 5 and "low_alert" in body
    assert c.get("/forecast", params={"at": "2018-02-14 05:00:00"}).status_code == 404
    assert c.get("/forecast", params={"at": "someday"}).status_code == 400
    assert c.get("/forecast/models").json()["chosen_config"]["type"] == "knn"


def test_api_forecast_needs_pkl(tmp_path, monkeypatch):
    import backend.routes_backend1 as r
    monkeypatch.setattr(r, "MODEL_PKL", str(tmp_path / "missing.pkl"))
    r._forecaster.cache_clear()
    try:
        res = TestClient(app).get("/forecast", params={"at": "2018-03-24 03:00:00"})
        assert res.status_code == 404 and "train_model" in res.json()["detail"]
    finally:
        r._forecaster.cache_clear()
