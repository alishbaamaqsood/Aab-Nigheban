import numpy as np
import pytest

from backend.real_data import analyse, load_cleaned_csv


def test_real_data_pipeline(tmp_path):
    t = np.arange(0, 600, 5.0)
    level = 20 + 0.12 * t                     # stand-in readings in cm
    csv_path = tmp_path / "clean.csv"
    csv_path.write_text("time,level\n" + "\n".join(f"{a},{b}" for a, b in zip(t, level)))
    tt, yy = load_cleaned_csv(str(csv_path))
    out = analyse(tt, yy, full_level=80.0)
    ev = out["fill_events"][0]
    assert ev["ivt_ok"]
    assert ev["bisection"]["time_min"] == pytest.approx(500.0, abs=1e-5)
    assert ev["actual_reading_min"] == pytest.approx(500.0)
