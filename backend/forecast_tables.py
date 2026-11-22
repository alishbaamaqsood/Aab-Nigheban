"""
Forecast model comparison  (Back End I - AI extension)

Compares every candidate model on the SAME chronological split, picks the
best on validation, scores all of them once on the test days, and saves the
chosen model's settings for the API.

Run (offline, ~1 min):
    python -m backend.forecast_tables --out docs/forecast_results.txt
Writes data/forecast_model.json (read by /forecast and /forecast/models).
Random Forest / Gradient Boosting need scikit-learn (Anaconda has it); they are
only compared here and are never needed by the API.
"""

import argparse
import json
import os
from datetime import timedelta

import numpy as np

from .ai_forecast import (build_dataset, select_and_test, model_config, HORIZONS, STEP_MIN,
                          TRAIN_DAYS, VALID_DAYS, WITHIN_CM, KNN, Shrunk, Ridge, Trend, Persistence)
from .real_data import load_cleaned_csv, read_start_time

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DATA_FILE = os.path.join(DATA_DIR, "tank1_clean.csv")
MODEL_JSON = os.path.join(DATA_DIR, "forecast_model.json")
DEPLOYABLE = (KNN, Shrunk, Ridge, Trend, Persistence)


class SklearnModel:
    def __init__(self, model, name):
        self.m, self.name = model, name

    def fit(self, d):
        self.m.fit(d.X, d.Y)
        return self

    def predict(self, d):
        return self.m.predict(d.X)


def sklearn_models() -> list:
    try:
        import warnings
        warnings.filterwarnings("ignore")
        from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
        from sklearn.multioutput import MultiOutputRegressor
    except Exception:           # scikit-learn missing or broken: compare numpy models only
        return []
    return [SklearnModel(RandomForestRegressor(200, min_samples_leaf=20, n_jobs=-1, random_state=0),
                         "Random Forest (200 trees)"),
            SklearnModel(MultiOutputRegressor(HistGradientBoostingRegressor(
                max_iter=200, learning_rate=0.05, random_state=0)), "Gradient Boosting")]


def compare(path: str = DATA_FILE) -> dict:
    t, y = load_cleaned_csv(path)
    t0 = read_start_time(path)
    d = build_dataset(t, y, t0_minute_of_day=t0.hour * 60 + t0.minute if t0 else 0.0)
    res = select_and_test(d, sklearn_models())
    # the API must run without scikit-learn: deploy the best model it can run
    ranked = sorted(range(len(res["results"])), key=lambda i: res["results"][i]["valid_mae"])
    best = res.pop("best")
    if not isinstance(best, DEPLOYABLE):
        raise RuntimeError("best model needs scikit-learn; deploy the best numpy model instead")
    t_start = float(d.t.min())
    split_info = {"train_days": TRAIN_DAYS, "valid_days": VALID_DAYS,
                  "test_from": (t0 + timedelta(minutes=t_start + TRAIN_DAYS * 1440)).strftime("%Y-%m-%d %H:%M") if t0 else None}
    return {"split": split_info, "sizes": res["sizes"], "horizons_min": [int(h * STEP_MIN) for h in HORIZONS],
            "within_cm": WITHIN_CM, "chosen_model": res["best_model"], "chosen_config": model_config(best),
            "results": [res["results"][i] for i in ranked]}


def report(c: dict) -> str:
    out = []
    p = out.append
    base = next(r for r in c["results"] if r["model"].startswith("Naive forecast"))
    best = next(r for r in c["results"] if r["model"] == c["chosen_model"])
    p("AI FORECAST - which model predicts the Tank 1 level best?")
    p(f"Samples: fit {c['sizes']['fit']}, validation {c['sizes']['valid']} (last {c['split']['valid_days']} of "
      f"{c['split']['train_days']} training days), test {c['sizes']['test']} (from {c['split']['test_from']})")
    p("Compared: 2 baseline methods (naive forecast, linear trend) and 4 ML models")
    p("(k-NN, Ridge regression, Random Forest, Gradient Boosting), several settings each.")
    p("Features: current level, change over the last 30 min / 1 h / 3 h / 6 h, hour of day.")
    p("Model chosen on VALIDATION mean MAE; TEST is scored once and never used to choose.")
    p(f"\nTABLE F1 - all models, sorted by validation error (cm). within2 = % of forecasts within +-{c['within_cm']:g} cm")
    hdr = " ".join(f"{h:>6}" for h in [f"{m}m" for m in c["horizons_min"]])
    p(f"{'model':<60} {'valid':>6} | {'test':>6} {'within2':>8} | test MAE by horizon: {hdr}")
    for r in c["results"]:
        mark = "  <- chosen" if r["model"] == c["chosen_model"] else ""
        hs = " ".join(f"{h['mae']:>6.2f}" for h in r["test"]["horizons"])
        p(f"{r['model'][:60]:<60} {r['valid_mae']:>6.3f} | {r['test']['mean_mae']:>6.3f} "
          f"{r['test']['within_2cm_pct']:>7.1f}% | {' ' * 21}{hs}{mark}")
    p("\nTABLE F2 - chosen model vs naive forecast (baseline) on the test days")
    p(f"{'horizon':>8} | {'naive MAE':>12} {'chosen MAE':>11} {'better by':>10} | {'naive within2':>16} {'chosen within2':>15}")
    for hb, hc in zip(base["test"]["horizons"], best["test"]["horizons"]):
        gain = 100 * (hb["mae"] - hc["mae"]) / hb["mae"]
        p(f"{str(hb['horizon_min']) + ' min':>8} | {hb['mae']:>12.3f} {hc['mae']:>11.3f} {gain:>9.1f}% | "
          f"{hb['within_2cm_pct']:>15.1f}% {hc['within_2cm_pct']:>14.1f}%")
    vg = 100 * (base["valid_mae"] - best["valid_mae"]) / base["valid_mae"]
    tg = 100 * (base["test"]["mean_mae"] - best["test"]["mean_mae"]) / base["test"]["mean_mae"]
    p(f"\nChosen: {c['chosen_model']}")
    p(f"Mean error vs naive forecast: {vg:.1f}% lower on validation, {tg:.1f}% lower on test.")
    p("Notes: the tank level mostly changes slowly, so the naive forecast ('no change') is a strong baseline,")
    p("especially 30 min ahead")
    p("(lambda = 0 there). Refills come suddenly and are hard to predict, which limits every model at 3-6 h.")
    p("The test days were harder than the validation days for ALL models (more refills), so test errors are higher.")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=DATA_FILE)
    ap.add_argument("--out", help="save the text report here")
    ap.add_argument("--json", default=MODEL_JSON)
    args = ap.parse_args(argv)
    c = compare(args.csv)
    text = report(c)
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    with open(args.json, "w", encoding="utf-8") as fh:
        json.dump(c, fh, indent=1)


if __name__ == "__main__":
    main()
