"""
Train the AI forecast model and save it  (Back End I - AI)

AI workflow, step 2 of 2 (step 1, backend/forecast_tables.py, chooses the model).

    data load karo -> k-NN train karo -> test karo -> models/knn_forecast.pkl mein save karo

Steps
-----
1. LOAD   data/tank1_clean.csv (cleaned 5-min Tank 1 readings) and build samples:
          features = current level, change over the last 30 min / 1 h / 3 h / 6 h, hour of day
          targets  = level change 30 min, 1 h, 2 h, 3 h and 6 h ahead
2. TRAIN  k-NN (k = 320, median, per-horizon lambda) on the first 30 days.
          These settings were chosen on validation by backend/forecast_tables.py.
3. TEST   on the remaining days (never seen in training): error (MAE, cm) and
          accuracy (% of forecasts within +-2 cm), compared with the naive forecast.
4. SAVE   the final model, refit on ALL data, to models/knn_forecast.pkl together with
          its settings and test results. The API loads this file for /forecast.

Run:
    python -m backend.train_model
"""

import argparse
import json
import os
import pickle
from datetime import datetime

from .ai_forecast import (build_dataset, split, score, model_from_config, Persistence,
                          HORIZONS, STEP_MIN, SELF_EXCLUDE_MIN, TRAIN_DAYS, WITHIN_CM)
from .real_data import load_cleaned_csv, read_start_time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_FILE = os.path.join(ROOT, "data", "tank1_clean.csv")
CHOICE_FILE = os.path.join(ROOT, "data", "forecast_model.json")     # written by forecast_tables
MODEL_FILE = os.path.join(ROOT, "models", "knn_forecast.pkl")
DEFAULT_CONFIG = {"type": "knn", "k": 320, "agg": "median", "lambdas": [0.0, 1.0, 1.0, 1.0, 1.0]}


def chosen_config(path: str = CHOICE_FILE) -> dict:
    """Model settings chosen on validation (falls back to the known best k-NN)."""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)["chosen_config"]
    return dict(DEFAULT_CONFIG)


def train_and_test(csv_path: str = DATA_FILE, config: dict | None = None, log=print) -> dict:
    config = config or chosen_config()

    # 1. LOAD
    t, y = load_cleaned_csv(csv_path)
    t0 = read_start_time(csv_path)
    offset = t0.hour * 60 + t0.minute if t0 else 0.0
    data = build_dataset(t, y, t0_minute_of_day=offset)
    _, _, train, test = split(data)
    log(f"1. Data loaded: {len(t)} readings -> {len(data.X)} samples "
        f"({len(train.X)} train, first {TRAIN_DAYS} days | {len(test.X)} test, after that)")

    # 2. TRAIN
    model = model_from_config(config).fit(train)
    log(f"2. Trained: {model.name}")

    # 3. TEST
    s = score(model, test)
    base = score(Persistence().fit(train), test)
    gain = 100 * (base["mean_mae"] - s["mean_mae"]) / base["mean_mae"]
    log(f"3. Test results ({len(test.X)} samples never seen in training):")
    log(f"   {'ahead':>7} | {'k-NN error':>10} {'naive error':>11} | {'k-NN acc':>8} {'naive acc':>9}")
    for h, hb in zip(s["horizons"], base["horizons"]):
        ahead = f"{h['horizon_min']} min" if h["horizon_min"] < 60 else f"{h['horizon_min'] // 60} h"
        log(f"   {ahead:>7} | {h['mae']:>8.3f} cm {hb['mae']:>8.3f} cm | {h['within_2cm_pct']:>7.1f}% "
            f"{hb['within_2cm_pct']:>8.1f}%")
    log(f"   overall: k-NN {s['mean_mae']:.3f} cm vs naive {base['mean_mae']:.3f} cm "
        f"({gain:.1f}% lower error), accuracy {s['within_2cm_pct']:.1f}% (within +-{WITHIN_CM:g} cm)")

    # final model for the API: all data, but never its own +-12 h neighbourhood
    final = model_from_config(config, exclude_minutes=SELF_EXCLUDE_MIN).fit(data)
    return {
        "model": final,
        "config": config,
        "name": final.name,
        "t0_minute_of_day": offset,
        "horizons_min": [int(h * STEP_MIN) for h in HORIZONS],
        "trained_on": os.path.basename(csv_path),
        "trained_at": datetime.now().isoformat(timespec="seconds"),
        "samples": {"train": len(train.X), "test": len(test.X), "final": len(data.X)},
        "test": {"mae_cm": s["mean_mae"], "within_2cm_pct": s["within_2cm_pct"],
                 "naive_mae_cm": base["mean_mae"], "improvement_pct": gain, "horizons": s["horizons"]},
    }


def save_model(bundle: dict, path: str = MODEL_FILE) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        pickle.dump(bundle, fh, protocol=pickle.HIGHEST_PROTOCOL)
    return path


def load_model(path: str = MODEL_FILE) -> dict:
    """Load the saved bundle. Only load .pkl files you made yourself (pickle can run code)."""
    with open(path, "rb") as fh:
        return pickle.load(fh)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Train, test and save the k-NN forecast model")
    ap.add_argument("--csv", default=DATA_FILE)
    ap.add_argument("--out", default=MODEL_FILE)
    args = ap.parse_args(argv)
    bundle = train_and_test(args.csv)
    path = save_model(bundle, args.out)
    print(f"4. Saved: {os.path.relpath(path, ROOT)} ({os.path.getsize(path) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
