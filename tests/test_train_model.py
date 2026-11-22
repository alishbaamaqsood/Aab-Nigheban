import numpy as np
import pytest

from backend.train_model import train_and_test, save_model, load_model
from backend.ai_forecast import build_dataset, predicted_levels


def write_csv(path, days=45, step=5.0):
    """Synthetic tank: daily drain pattern, refilled every 3 days."""
    t = np.arange(0, days * 1440, step)
    level, rows = 60.0, []
    for ti in t:
        if ti % (3 * 1440) < step:
            level = 60.0
        level = max(level - (0.004 + 0.003 * np.sin(2 * np.pi * ti / 1440)) * step, 0.0)
        rows.append(f"{ti},{level:.2f}")
    path.write_text("time,level\n" + "\n".join(rows))
    return t


def test_train_test_save_load(tmp_path):
    csv = tmp_path / "clean.csv"
    write_csv(csv)
    logs = []
    bundle = train_and_test(str(csv), {"type": "knn", "k": 10, "agg": "median", "lambdas": None}, logs.append)
    assert bundle["samples"]["train"] > 0 and bundle["samples"]["test"] > 0
    assert bundle["test"]["mae_cm"] < bundle["test"]["naive_mae_cm"]          # learned the daily pattern
    assert any(line.startswith("3. Test results") for line in logs)

    path = save_model(bundle, str(tmp_path / "models" / "m.pkl"))
    loaded = load_model(path)
    assert loaded["config"]["k"] == 10 and loaded["horizons_min"] == [30, 60, 120, 180, 360]
    t = np.loadtxt(csv, delimiter=",", skiprows=1)
    d = build_dataset(t[:, 0], t[:, 1])
    assert np.allclose(predicted_levels(loaded["model"], d), predicted_levels(bundle["model"], d))
