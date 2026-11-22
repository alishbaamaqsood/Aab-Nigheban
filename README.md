# AquaGuard - Predicting Water-Tank Level and Preventing Overflow using Numerical Methods with AI-Assisted Demand Forecasting

**Smart water-tank monitoring with numerical methods and AI** – a Numerical Computing semester project.

AquaGuard uses real readings from an ultrasonic sensor on a water tank (Mendeley *Tank 1* dataset,
14 Feb – 3 Apr 2018, ~89,000 readings). It works out how much water the tank holds, when it becomes full
or low, estimates the level between readings, and forecasts the level up to 6 hours ahead.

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
| | Real-data results | Full / low times on real data, compared with the actual sensor readings |
| | API | `/simulate`, `/integrate`, `/root`, `/error-tables`, `/real-data` |
| Quality | Tests | 52 automated tests (`pytest`), plus a cross-check of every method against SciPy / scikit-learn (all passed) |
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
| Root finding (real data) | 9 full and 9 low events; predicted times within **~1.5–2 min** of the real sensor readings | [real_data_results.md](docs/real_data_results.md) |
| Interpolation | Rebuilding hidden 5-min readings from 10-min data: mean error **0.13 cm**; more than ~4 points makes Newton's Forward worse (Runge) | [interpolation_results.md](docs/interpolation_results.md) |
| AI forecast | **k-NN (k = 320, median)** chosen; **25.7 %** lower error than the naive forecast on validation, **6.2 %** lower 6 h ahead on test | [forecast_results.md](docs/forecast_results.md) |

---

## Tech stack

| Layer | Tools |
|---|---|
| Back end | Python, FastAPI, NumPy (all numerical methods written by hand) |
| Data preparation (offline) | pandas, openpyxl |
| Model comparison (offline) | scikit-learn (Random Forest, Gradient Boosting – for comparison only) |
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
│   ├── real_data.py            methods on real data + report
│   ├── error_tables.py         simulated-tank error tables
│   ├── interpolation_tables.py interpolation error tables
│   ├── forecast_tables.py      model comparison (chooses the best model)
│   ├── train_model.py          trains + tests k-NN, saves models/knn_forecast.pkl
│   └── report_format.py        Markdown report helpers
├── data/
│   ├── tank1_clean.csv         cleaned 5-min readings (used by the API)
│   ├── interpolation_tables.json, forecast_model.json   pre-computed results for the API
├── models/
│   └── knn_forecast.pkl        trained k-NN forecast model (loaded by /forecast)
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
| GET | `/real-data` | Real Tank 1: daily averages, full / low events |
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
