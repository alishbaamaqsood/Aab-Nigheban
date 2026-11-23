# Back End I – Real Data, Interpolation & AI Forecast

Code: `backend/data_cleaning.py`, `backend/interpolation.py`, `backend/interpolation_tables.py`,
`backend/ai_forecast.py`, `backend/forecast_tables.py`, `backend/train_model.py`, `backend/routes_backend1.py`
Tests: `python -m pytest` · Tables for the report: `python -m backend.interpolation_tables --out docs/interpolation_results.md`
(also refreshes `data/interpolation_tables.json`, which the API serves; takes ~1 min)

## Methods
- **Newton's Forward**: equally spaced points, forward difference table, starts at the reading just left of x.
- **Lagrange**: any spacing; we use the readings centred around x.
- Default 4 points. On real data 2–4 points is best; more points make Newton's Forward swing (Runge's phenomenon).
- Same points → same polynomial → same answer from both methods.

## Endpoints (for the front end)
| Method | Path | Body / query | Returns |
|---|---|---|---|
| POST | `/interpolate` | `{x_points, y_points, x: [...], method: "newton_forward"\|"lagrange"\|"both"}` | `newton_forward[]`, `lagrange[]`, `difference_table` |
| GET | `/interpolate/level` | `?at=2018-02-17 09:25:00` (or minutes) `&method=lagrange&n_points=4` | `level_cm`, `at_clock` – level of Tank 1 at any moment |
| GET | `/interpolate/error-tables` | – | `simulator`, `gap_size`, `number_of_points`, `worked_example` |
| GET | `/forecast` | `?at=2018-03-24 03:00:00&low=14.7` | `current_cm`, `forecast[]` (30 min … 6 h: `clock`, `predicted_cm`, `actual_cm`), `low_alert{expected_clock, already_low}` |
| GET | `/forecast/models` | – | every model's validation/test error, `chosen_model` |

`/interpolate/level` returns 404 for a time outside the data or inside a long gap (no readings to interpolate from).

## Link with root finding
`python -m backend.real_data data/tank1_clean.csv --raw data/tank1_raw.csv --full 60.3 --low 14.7 --interp lagrange --out docs/real_data_results.md`
uses the Lagrange curve between readings (`make_level_function`) → compared in `docs/real_data_results.md` (Table R4).

## AI forecast
- Task: from the last 6 h, predict the level 30 min, 1 h, 2 h, 3 h and 6 h ahead.
- Features: current level, change over the last 30 min / 1 h / 3 h / 6 h, hour of day.
- Split by time: 30 training days (last 7 = validation, used to choose), then ~18 test days.
- Compared: 2 baselines (naive forecast, linear trend) and 4 ML models: k-NN (k = 10…320, mean/median,
  with per-horizon shrinkage), Ridge, Random Forest, Gradient Boosting → **k-NN (k=320, median)** chosen on validation.
- **Workflow (2 steps, each file has one job):**
  1. `python -m backend.forecast_tables --out docs/forecast_results.md` - **choose** the model: compares all
     34 versions, picks the best on validation, writes `data/forecast_model.json` and the report (~1 min).
  2. `python -m backend.train_model` - **train, test and save** the chosen model: train on the first 30 days,
     test on the rest, save `models/knn_forecast.pkl` (final model refit on all data + settings + test results).
- `/forecast` loads only `models/knn_forecast.pkl`; `/forecast/models` shows `data/forecast_model.json`.
  The API needs only numpy.
- `low_alert` = when the forecast curve falls below `low` cm (Bisection on the forecast).
- `/forecast` returns 404 when there are not 6 h of gap-free readings before `at`.
