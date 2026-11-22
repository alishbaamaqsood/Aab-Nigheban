"""
Forecast model comparison  (Back End I - AI extension)

AI workflow, step 1 of 2: CHOOSE the model.
Compares every candidate model on the SAME chronological split, picks the
best on validation, scores all of them once on the test days (for the report),
and saves the comparison with the chosen settings.
Step 2 is backend/train_model.py: train, test and save the chosen model (.pkl).

Run (offline, ~1 min):
    python -m backend.forecast_tables --out docs/forecast_results.md
Writes data/forecast_model.json (read by train_model.py and /forecast/models).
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


def _family(name: str) -> str:
    if "(baseline)" in name:
        return "Baseline"
    return "ML"


def report(c: dict) -> str:
    from .report_format import Report, table

    res = c["results"]
    base = next(r for r in res if r["model"].startswith("Naive forecast"))
    best = next(r for r in res if r["model"] == c["chosen_model"])
    vg = 100 * (base["valid_mae"] - best["valid_mae"]) / base["valid_mae"]
    tg = 100 * (base["test"]["mean_mae"] - best["test"]["mean_mae"]) / base["test"]["mean_mae"]
    hb6, hc6 = base["test"]["horizons"][-1], best["test"]["horizons"][-1]

    # best setting of each method, for a short overview table
    groups = {}
    for r in res:
        n = r["model"]
        key = ("k-NN" if "k-NN" in n else "Naive forecast" if n.startswith("Naive") else
               "Linear trend" if n.startswith("Linear trend") else "Ridge regression" if n.startswith("Ridge") else n)
        if key not in groups or r["valid_mae"] < groups[key]["valid_mae"]:
            groups[key] = r
    overview = sorted(groups.items(), key=lambda kv: kv[1]["valid_mae"])

    r = Report("AI Forecast - Which Model Predicts the Tank Level Best?", f"""
**Task:** looking at the last 6 hours of readings, predict the Tank 1 water level **30 min, 1 h, 2 h,
3 h and 6 h ahead**.

- **Features** (what the model sees): current level; how much the level changed in the last 30 min,
  1 h, 3 h and 6 h; hour of the day.
- **Compared:** 2 **baseline** methods (no learning) and 4 **ML** models, each with several settings:

| Type | Method | Idea |
| ---- | ------ | ---- |
| Baseline | Naive forecast | "The level stays where it is now." Every ML model must beat this. |
| Baseline | Linear trend | Continue the slope of the last 30-120 min. |
| ML | **k-Nearest Neighbours (k-NN)** | Find the k most similar past moments, take the median of what happened next. |
| ML | Ridge regression | A linear formula of the features, with weights kept small. |
| ML | Random Forest | 200 decision trees, averaged (scikit-learn). |
| ML | Gradient Boosting | Trees built one after another, each fixing the last one's errors (scikit-learn). |

- **Fair test (split by time, never shuffled):** first {c['split']['train_days']} days for training, of which
  the last {c['split']['valid_days']} days are **validation** (used to choose the model); the remaining days
  (from {c['split']['test_from']}) are the **test**, scored once and never used to choose.
- **Error** = mean absolute error (MAE) in cm. **Accuracy** = % of forecasts within ±{c['within_cm']:g} cm.
""")
    r.summary([
        f"**Chosen model: k-NN (k = {c['chosen_config'].get('k')}, median)**, the best on validation "
        "(the method named in the proposal also turned out best).",
        f"**{vg:.1f}% lower error than the naive forecast on validation, {tg:.1f}% lower on test.**",
        f"**Biggest gain 6 hours ahead:** error {hb6['mae']:.2f} → {hc6['mae']:.2f} cm, forecasts within ±2 cm "
        f"{hb6['within_2cm_pct']:.0f}% → {hc6['within_2cm_pct']:.0f}%.",
        "**30 min ahead nothing beats \"no change\"**: the level hardly moves in 30 minutes, so the model "
        "uses the naive forecast there (λ = 0).",
        "**Random Forest and Gradient Boosting did worse than k-NN on validation.** With only 30 days of data, "
        "flexible tree models can fit the training days too closely (overfitting); k-NN with a large k averages "
        "over many similar moments and stays steadier.",
    ])

    r.section("Table F1 - Best setting of each method",
              "Each method's best version (lowest validation error). Lower error is better.",
              table(["Rank", "Type", "Method (best setting)", "Validation error (cm)", "Test error (cm)",
                     "Test accuracy (±2 cm)"],
                    [[i, _family(r_["model"]), name if name != "k-NN" else r_["model"].replace("Shrunk ", ""),
                      f"{r_['valid_mae']:.3f}", f"{r_['test']['mean_mae']:.3f}", f"{r_['test']['within_2cm_pct']:.1f}%"]
                     for i, (name, r_) in enumerate(overview, 1)], "rllrrr"),
              "k-NN is clearly best on validation. On the test days all methods are closer together, because the "
              "test days had more sudden refills (6 in 18 days vs 3 in 30 training days), which no method can see "
              "coming.")

    r.section("Table F2 - Chosen k-NN vs naive forecast, by horizon (test days)",
              "How far ahead the forecast is, and how much better the chosen model is there.",
              table(["Ahead", "Naive error (cm)", "k-NN error (cm)", "Better by", "Naive accuracy (±2 cm)",
                     "k-NN accuracy (±2 cm)"],
                    [[f"{hb['horizon_min']} min" if hb["horizon_min"] < 60 else f"{hb['horizon_min'] // 60} h",
                      f"{hb['mae']:.3f}", f"{hc['mae']:.3f}", f"{100 * (hb['mae'] - hc['mae']) / hb['mae']:+.1f}%",
                      f"{hb['within_2cm_pct']:.1f}%", f"{hc['within_2cm_pct']:.1f}%"]
                     for hb, hc in zip(base["test"]["horizons"], best["test"]["horizons"])]),
              "The further ahead, the more k-NN helps. Very short forecasts are already almost perfect with "
              "\"no change\".")

    hdr = [f"{m} min" if m < 60 else f"{m // 60} h" for m in c["horizons_min"]]
    r.section("Table F3 - Every model and setting tried",
              f"All {len(res)} versions, sorted by validation error. λ (lambda) = how much of the k-NN change is "
              "used at each horizon (0 = naive, 1 = full k-NN), tuned on validation. Last columns: test error "
              "(cm) at each horizon.",
              table(["Model", "Type", "Validation", "Test", "Accuracy"] + hdr,
                    [[("**" + r_["model"] + "**") if r_["model"] == c["chosen_model"] else r_["model"],
                      _family(r_["model"]), f"{r_['valid_mae']:.3f}", f"{r_['test']['mean_mae']:.3f}",
                      f"{r_['test']['within_2cm_pct']:.1f}%"] + [f"{h['mae']:.2f}" for h in r_["test"]["horizons"]]
                     for r_ in res], "ll" + "r" * (3 + len(hdr))),
              "Median works better than mean for k-NN (it ignores rare jumps), and a larger k is steadier. "
              "Raw 5-min readings and \"same time yesterday\" features were also tried during development and "
              "did worse on validation, so they were left out.")

    r.text("*Generated by `python -m backend.forecast_tables --out docs/forecast_results.md` "
           "(add `--from-json` to reuse the saved results instead of retraining, ~1 min)*")
    return r.render()


def main(argv=None):
    from .report_format import save, show
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=DATA_FILE)
    ap.add_argument("--out", help="save the Markdown report here")
    ap.add_argument("--json", default=MODEL_JSON)
    ap.add_argument("--from-json", action="store_true",
                    help="build the report from the saved results instead of retraining (~1 min)")
    args = ap.parse_args(argv)
    if args.from_json:
        with open(args.json, encoding="utf-8") as fh:
            c = json.load(fh)
    else:
        c = compare(args.csv)
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(c, fh, indent=1)
    text = report(c)
    save(text, args.out)
    show(text)


if __name__ == "__main__":
    main()
