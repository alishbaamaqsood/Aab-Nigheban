# AquaGuard - Predicting Water-Tank Level and Preventing Overflow using Numerical Methods with AI-Assisted Demand Forecasting

**Smart water-tank monitoring with numerical methods and AI** – a Numerical Computing semester project.

AquaGuard uses real readings from an ultrasonic sensor on a water tank (Mendeley *Tank 1* dataset,
14 Feb – 3 Apr 2018, ~89,000 readings). It works out how much water the tank holds, when it becomes full
or low, estimates the level between readings, and forecasts the level up to 6 hours ahead.

## The problem (given by our instructor)

> **Predicting Water-Tank Level and Preventing Overflow** – Estimate the changing water level from inflow and
> outflow rates, then identify when a tank may overflow or become empty.

| Part of the problem | How AquaGuard answers it | Where |
|---|---|---|
| Estimate the changing level from **inflow and outflow rates** | V(t) = V0 + ∫(inflow − outflow) dt with **Trapezoidal** and **Simpson's 1/3**, checked against the exact level; on real data, inflow / outflow per day read from the level change | [scenario_results.md](docs/scenario_results.md), [real_data_results.md](docs/real_data_results.md) |
| Identify when the tank may **overflow** or become **empty** | **IVT** check, then **Bisection** and **Newton-Raphson** solve V(t) = capacity and V(t) = 0; also how long it spills / stays dry | same reports, `POST /scenario` |
| (extension) Level between readings | Newton's Forward and Lagrange interpolation | [interpolation_results.md](docs/interpolation_results.md) |
| (extension) Warn before it happens | k-NN forecast up to 6 h ahead with a low-level alert | [forecast_results.md](docs/forecast_results.md) |

> **Deadline:** 4 December · **Status:** back end complete · front end and deployment in progress

---

## Project status

### Done

| Module | Part | Details |
|---|---|---|
| Back End I – Real Data, Interpolation & AI | Data cleaning | 13 Excel files merged, invalid readings removed, sensor distance → water level, 5-min median, gaps marked |
| | Interpolation | Newton's Forward and Lagrange, error check by hiding real readings, Runge's phenomenon shown |
| | AI forecast | k-NN compared with 2 baselines and 3 other ML models; best model chosen on validation, trained, tested and saved as `models/knn_forecast.pkl` |
| | API | `/interpolate`, `/interpolate/level`, `/interpolate/error-tables`, `/forecast`, `/forecast/models` |
| Back End II – Simulation, Integration & Root Finding | Simulator | Synthetic tank with exact answers, used to measure true errors |
| | Integration | Trapezoidal and Simpson's 1/3: volume change and average level |
| | Root finding | IVT check, Bisection and Newton-Raphson: when the tank becomes full / low |
| | Error tables | Error, order of convergence, iterations vs tolerance |
| | **Inflow / outflow model** | Pump inflow + household outflow → level by Trapezoidal / Simpson's 1/3 (vs exact) → overflow and empty times by IVT + Bisection / Newton-Raphson, with spilled water and unmet demand |
| | Real-data results | Full / low and overflow (brim) / empty times on real data vs the actual sensor readings; daily inflow / outflow from the level |
| | API | `/scenario`, `/simulate`, `/integrate`, `/root`, `/error-tables`, `/real-data` |
| Quality | Tests | 61 automated tests (`pytest`), plus a cross-check of every method against SciPy / scikit-learn (all passed) |
| | Reports | Readable result reports in [`docs/`](docs/README.md) |

### Left

| Task | Module | Notes |
|---|---|---|
| React + Tailwind dashboard | Front End | Layout, graphs (Recharts), alerts; endpoints are listed in [`docs/backend1_api.md`](docs/backend1_api.md) and [`docs/backend2_api.md`](docs/backend2_api.md) |
| Animated tank replay | Front End | Replays the dataset (not a live sensor); use `/real-data` and `/interpolate/level` |
| Connect front end to API | Front End | Axios calls to the FastAPI endpoints |
| Deploy on Vercel | Front End | Back end needs only `numpy`, `fastapi`, `pydantic` at run time |
| Report, slides, viva prep | Everyone | Tables and explanations are ready in [`docs/`](docs/README.md) |
| Confirm the `field1` meaning | Back End I | We treat it as sensor-to-water distance (level = 88 − field1), based on the data pattern; see [Data notes](#data-notes) |

---

## Team

| Module | Responsible |
|---|---|
| Back End I: Real Data, Interpolation & AI | Fiza Khan (team lead) |
| Back End II: Simulation, Integration & Root Finding | Alishba Maqsood Alam |
| Front End: Dashboard & Visualization | M. Abubakar Afzal |

---

## Key results

| Topic | Result | Report |
|---|---|---|
| Integration (simulated) | Simpson's 1/3 error **8.7×10⁻⁷ L** vs Trapezoidal **0.027 L** (5-min steps); orders 4 and 2, as theory says | [error_tables.md](docs/error_tables.md) |
| Root finding (simulated) | Tank full at **09:13**; Newton-Raphson **4** iterations vs Bisection **26** | [error_tables.md](docs/error_tables.md) |
| Inflow / outflow (the problem) | Example day: **overflow at 05:59** (721 L spilled until the pump stops at 06:30), **empty at 21:19**; Simpson's 1/3 level error **3×10⁻⁵ L** vs Trapezoidal **0.32 L** (5-min steps) | [scenario_results.md](docs/scenario_results.md) |
| Root finding (real data) | 9 full and 9 low events; predicted times within **~1.5–2 min** of the real sensor readings | [real_data_results.md](docs/real_data_results.md) |
| Interpolation | Rebuilding hidden 5-min readings from 10-min data: mean error **0.13 cm**; more than ~4 points makes Newton's Forward worse (Runge) | [interpolation_results.md](docs/interpolation_results.md) |
| AI forecast | **k-NN (k = 320, median)** chosen; **25.7 %** lower error than the naive forecast on validation, **6.2 %** lower 6 h ahead on test; test accuracy **85.7 %** (within ±2 cm) | [forecast_results.md](docs/forecast_results.md) |

---

## AI forecast model

**Task:** from the last 6 hours of readings, predict the water level 30 min, 1 h, 2 h, 3 h and 6 h ahead,
and warn when the tank will run low.

**Features:** current level; change in level over the last 30 min, 1 h, 3 h and 6 h; hour of the day.

**Data split** (by time, never shuffled, so the model never sees the future):

| Part | Days | Samples | Used for |
|---|---|---|---|
| Training | first 23 days | 5,010 | fitting the models |
| Validation | next 7 days | 1,469 | choosing the best model and its settings |
| Test | last ~18 days (from 16 Mar) | 3,810 | final score, used once, never for choosing |

**Workflow** (one job per file):

| Step | File | What it does | Output |
|---|---|---|---|
| 1. Choose | `backend/forecast_tables.py` | Compares 34 versions of 2 baselines + 4 ML models on validation | `data/forecast_model.json`, `docs/forecast_results.md` |
| 2. Train, test, save | `backend/train_model.py` | Trains the chosen k-NN on the training days, tests it on the test days, refits on all data | `models/knn_forecast.pkl` |
| Use | `/forecast` API | Loads `models/knn_forecast.pkl` | Forecast + low-level alert |

**Test results** (chosen k-NN vs naive forecast "level stays the same"):

| Ahead | 30 min | 1 h | 2 h | 3 h | 6 h | Overall |
|---|---|---|---|---|---|---|
| k-NN error (cm) | 0.61 | 1.14 | 2.07 | 2.91 | 4.92 | **2.33** |
| Naive error (cm) | 0.61 | 1.12 | 2.10 | 3.02 | 5.25 | 2.42 |
| k-NN accuracy (±2 cm) | 96.0 % | 93.9 % | 88.7 % | 84.9 % | 65.1 % | **85.7 %** |

The model file `models/knn_forecast.pkl` holds the trained model, its settings and these test results.
k-NN is a "lazy" learner: the stored training samples are the model. When forecasting a moment, the API
ignores samples within 12 hours of it, so it can never "remember" the answer.

---

## Tech stack

| Layer | Tools |
|---|---|
| Back end | Python, FastAPI, NumPy (all numerical methods written by hand) |
| Data preparation (offline) | pandas, openpyxl |
| Model comparison (offline) | scikit-learn (Random Forest, Gradient Boosting – for comparison only) |
| Model storage | pickle (`models/knn_forecast.pkl`) |
| Front end | React, Tailwind CSS, Recharts, Axios |
| Deployment | Vercel |
| Testing | pytest |

---

## Project structure

```
AquaGuard/
├── backend/
│   ├── main.py                 FastAPI app (both routers)
│   ├── routes_backend1.py      API: interpolation, forecast
│   ├── routes_backend2.py      API: simulation, integration, root finding, real data
│   ├── data_cleaning.py        Excel files → data/tank1_clean.csv
│   ├── interpolation.py        Newton's Forward, Lagrange
│   ├── ai_forecast.py          k-NN and other forecast models
│   ├── simulator.py            synthetic tank with exact answers
│   ├── integration.py          Trapezoidal, Simpson's 1/3
│   ├── root_finding.py         IVT, Bisection, Newton-Raphson
│   ├── scenario.py             inflow / outflow → level, overflow & empty times (the problem)
│   ├── real_data.py            methods on real data, daily inflow / outflow + report
│   ├── error_tables.py         simulated-tank error tables
│   ├── interpolation_tables.py interpolation error tables
│   ├── forecast_tables.py      model comparison (chooses the best model)
│   ├── train_model.py          trains + tests k-NN, saves models/knn_forecast.pkl
│   └── report_format.py        Markdown report helpers
├── data/
│   ├── tank1_clean.csv         cleaned 5-min readings (used by the API)
│   ├── interpolation_tables.json   pre-computed interpolation tables (for the API)
│   └── forecast_model.json         model comparison + chosen settings (AI step 1)
├── models/
│   └── knn_forecast.pkl        trained k-NN forecast model (AI step 2, loaded by /forecast)
├── docs/                       result reports and API docs (start at docs/README.md)
├── tests/                      pytest tests
└── requirements.txt
```

---

## Run it locally

```bash
pip install -r requirements.txt
python -m uvicorn backend.main:app --reload
```

Open **http://127.0.0.1:8000/docs** to try every endpoint in the browser.

```bash
python -m pytest          # run all tests
```

Re-create the cleaned data (needs the 13 Mendeley `.xlsx` files in `data/`) and the reports:

```bash
python -m backend.data_cleaning
python -m backend.scenario --out docs/scenario_results.md
python -m backend.error_tables --out docs/error_tables.md
python -m backend.real_data data/tank1_clean.csv --raw data/tank1_raw.csv --full 60.3 --low 14.7 --interp lagrange --out docs/real_data_results.md
python -m backend.interpolation_tables --out docs/interpolation_results.md
python -m backend.forecast_tables --out docs/forecast_results.md   # AI step 1: choose the best model
python -m backend.train_model                                       # AI step 2: train, test, save .pkl
```

---

## API endpoints

| Method | Endpoint | What it gives |
|---|---|---|
| GET | `/health` | Server check |
| GET | `/simulate` | Simulated tank data (graphs / animation) |
| POST | `/integrate` | Trapezoidal & Simpson's 1/3 on any readings |
| GET | `/integrate/simulated` | Integration error tables |
| POST | `/root` | IVT + Bisection & Newton-Raphson: when the level crosses a target |
| GET | `/root/simulated` | Root-finding error tables |
| GET | `/error-tables` | All simulated-tank tables |
| POST | `/scenario` | **Inflow & outflow → level, overflow and empty times** (the problem) |
| GET | `/scenario/default` | Ready example scenario |
| GET | `/scenario/error-table` | Level error vs step size |
| GET | `/real-data` | Real Tank 1: daily averages, daily inflow / outflow, full / low and overflow / empty events |
| POST | `/interpolate` | Newton's Forward & Lagrange on any points |
| GET | `/interpolate/level?at=…` | Tank 1 level at any moment |
| GET | `/interpolate/error-tables` | Interpolation error tables |
| GET | `/forecast?at=…` | Level 30 min – 6 h ahead + low-level alert |
| GET | `/forecast/models` | Comparison of all forecast models |

Full request / response details: [`docs/backend1_api.md`](docs/backend1_api.md), [`docs/backend2_api.md`](docs/backend2_api.md).

---

## Data notes

- **Dataset:** Mendeley Data, *Tank 1*: https://data.mendeley.com/datasets/s6tt6j22p9/2
- **`field1`** is taken as the distance from the sensor down to the water (it rises slowly as water is
  used and drops suddenly at a refill), so **water level = 88 − field1** (cm).
- Readings outside the sensor range (19–88 cm) are removed; gaps up to 15 min are filled, longer gaps are
  left empty and never guessed.
- Full / low thresholds are **60.3 cm / 14.7 cm**, between the sensor's 1-cm steps, so each crossing time
  is well defined.
- The raw Excel files and `tank1_raw.csv` are not in the repository (see `.gitignore`).
