# Aab Nigheban - Predicting Water-Tank Level and Preventing Overflow using Numerical Methods with AI-Assisted Demand Forecasting

**Smart water-tank monitoring with numerical methods and AI** – a Numerical Computing semester project.

Aab Nigheban uses real readings from an ultrasonic sensor on a water tank (Mendeley *Tank 1* dataset,
14 Feb – 3 Apr 2018, ~89,000 readings). It works out how much water the tank holds, when it becomes full
or low, estimates the level between readings, and forecasts the level up to 6 hours ahead.

## Live demo

| | Link |
|---|---|
| **Web app** (Aab Nigheban) | **https://aab-nigheban.vercel.app** |
| **Backend API** | **https://aab-nigheban-api.vercel.app** |
| API docs (try every endpoint) | https://aab-nigheban-api.vercel.app/docs |

Both are deployed on Vercel and update automatically when `main` changes. The first request after a
quiet period can take 1–3 s while the free-plan server wakes up.

## The problem (given by our instructor)

> **Predicting Water-Tank Level and Preventing Overflow** – Estimate the changing water level from inflow and
> outflow rates, then identify when a tank may overflow or become empty.

| Part of the problem | How Aab Nigheban answers it | Where |
|---|---|---|
| Estimate the changing level from **inflow and outflow rates** | V(t) = V0 + ∫(inflow − outflow) dt with **Trapezoidal** and **Simpson's 1/3**, checked against the exact level; on real data, inflow / outflow per day read from the level change | [scenario_results.md](docs/scenario_results.md), [real_data_results.md](docs/real_data_results.md) |
| Identify when the tank may **overflow** or become **empty** | **IVT** check, then **Bisection** and **Newton-Raphson** solve V(t) = capacity and V(t) = 0; also how long it spills / stays dry | same reports, `POST /scenario` |
| (extension) Level between readings | Newton's Forward and Lagrange interpolation | [interpolation_results.md](docs/interpolation_results.md) |
| (extension) Warn before it happens | k-NN forecast up to 6 h ahead with a low-level alert | [forecast_results.md](docs/forecast_results.md) |

> **Deadline:** 4 December · **Status:** complete – back end, front end, deployment, security, report, slides, demo and viva all done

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
| Front End: Dashboard & Visualization | Web app | React + Vite app with 6 pages (below), connected to the API |
| | Deployment | Back end and front end on Vercel ([Live demo](#live-demo)) |
| Quality | Tests | 67 automated tests (`pytest`), plus a cross-check of every method against SciPy / scikit-learn (all passed) |
| | Reports | Readable result reports in [`docs/`](docs/README.md) |
| | Security | HTTPS, CORS restriction, rate limiting, input and size limits, security headers, safe errors (see [Security](#security)) |
| Submission | Report and slides | Project report and presentation slides completed |
| | Demo and viva | Live demo given to the instructor; viva done |
| | `field1` meaning | Confirmed: sensor-to-water distance, so level = 88 − field1 (see [Data notes](#data-notes)) |

### Left

Nothing – the project is complete.

---

## Web app pages

| Page | What it shows | Methods behind it |
|---|---|---|
| **Home** | The problem, the approach and the key numbers | – |
| **Tank Simulator** | Set pump times / rates (inflow) and household use (outflow); see the level over 24 h and the exact overflow and empty times | Trapezoidal, Simpson's 1/3, IVT, Bisection, Newton-Raphson |
| **Live Replay** | The real Tank 1 data replayed like a live tank: status, events found by root finding, daily inflow / outflow, alerts | Root finding, numerical differentiation, k-NN |
| **Methods Lab** | Step-by-step views of integration, root finding and interpolation (error vs step size, bisection vs Newton, Runge's phenomenon) | All numerical methods |
| **AI Forecast** | Level 30 min – 6 h ahead from the last 6 hours, compared with what really happened; model comparison | k-NN (+ Bisection for the low-level time) |
| **Results** | All result tables, with CSV export | – |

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
| Front end | React, Vite, Tailwind CSS, Recharts, Axios, Motion |
| Deployment | Vercel (FastAPI serverless function + static Vite build) |
| Testing | pytest |

---

## Project structure

```
Aab-Nigheban/
├── api/
│   └── index.py                Vercel entry point (loads backend.main:app)
├── backend/
│   ├── main.py                 FastAPI app (both routers, CORS)
│   ├── security.py             rate limit, size limit, security headers, safe errors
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
├── frontend/                   React + Vite web app (vercel.json: security headers)
│   └── src/                    pages (Dashboard, Simulator, Replay, Methods, Forecast, Results),
│                               api.js (all API calls), config.js (API address)
├── docs/                       result reports and API docs (start at docs/README.md)
├── tests/                      pytest tests
├── vercel.json, .vercelignore  backend deployment settings
└── requirements.txt
```

---

## Run it locally

```bash
pip install -r requirements.txt
python -m uvicorn backend.main:app --reload
```

Open **http://127.0.0.1:8000/docs** to try every endpoint in the browser.

Web app (in a second terminal, needs Node.js):

```bash
cd frontend
npm install
npm run dev -- --port 5173 --host 127.0.0.1
```

Open **http://127.0.0.1:5173**. It calls the API at `http://127.0.0.1:8000` by default; set
`VITE_API_BASE` to use another address (on Vercel it points to the deployed API).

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

## Deployment (Vercel)

| Project | Root directory | Framework | Notes |
|---|---|---|---|
| Backend API | `.` (repository root) | FastAPI | `api/index.py` loads the app; `vercel.json` bundles `backend/`, `data/`, `models/` |
| Web app | `frontend` | Vite | Environment variable `VITE_API_BASE` = the backend URL (read at build time) |

`.vercelignore` applies to both projects, so it must never ignore `frontend/`.

---

## Security

The web app and the API are public, so both have basic protection against common web attacks.
The app has no login, database or personal data, so the main risks are flooding the server with
requests, sending oversized inputs, and attacks through the browser.

| Protection | What it stops | Where |
|---|---|---|
| **HTTPS only** | Data being read or changed on the way; browsers are told to always use HTTPS (HSTS) | Vercel + security headers |
| **CORS restriction** | Other websites calling the API from a visitor's browser; only the Aab Nigheban web app (and local dev servers) may | `backend/main.py` |
| **Rate limiting** | One client flooding the server (denial of service): at most 120 requests per minute per IP, then `429 Too Many Requests` | `backend/security.py` |
| **Request size limit** | Huge uploads: bodies over 1 MB get `413` | `backend/security.py` |
| **Input validation** | Requests that would keep the server busy: limits on list sizes (20,000 readings, 50 interpolation points), step size, simulated time and tolerance; bad values get `422` | `backend/routes_backend1.py`, `backend/routes_backend2.py` |
| **Security headers** | Clickjacking (showing the site inside another site's frame), content-type sniffing, leaking the page address | `backend/security.py`, `frontend/vercel.json` |
| **Content-Security-Policy** | Script injection (XSS): the web app may load code only from itself, Google Fonts and the API | `frontend/vercel.json` |
| **Safe error messages** | Leaking code details: an unexpected error returns only "Internal server error" | `backend/security.py` |

Vercel also gives built-in DDoS protection on every deployment. The rate limit is kept in memory, so
each running copy of the server counts on its own; it is a first line of defence.

Settings (environment variables on the backend Vercel project):

| Variable | Default | Meaning |
|---|---|---|
| `ALLOWED_ORIGINS` | the Aab Nigheban web app + local dev servers | websites allowed to call the API (comma-separated) |
| `RATE_LIMIT` | `120` | requests per minute per IP (`0` turns it off) |
| `MAX_BODY_BYTES` | `1048576` (1 MB) | largest request body allowed |

The protections are checked by `tests/test_security.py`.

---

## Data notes

- **Dataset:** Mendeley Data, *Tank 1*: https://data.mendeley.com/datasets/s6tt6j22p9/2
- **`field1`** is the distance from the sensor down to the water (it rises slowly as water is
  used and drops suddenly at a refill), so **water level = 88 − field1** (cm).
- Readings outside the sensor range (19–88 cm) are removed; gaps up to 15 min are filled, longer gaps are
  left empty and never guessed.
- Full / low thresholds are **60.3 cm / 14.7 cm**, between the sensor's 1-cm steps, so each crossing time
  is well defined.
- The raw Excel files and `tank1_raw.csv` are not in the repository (see `.gitignore`).
