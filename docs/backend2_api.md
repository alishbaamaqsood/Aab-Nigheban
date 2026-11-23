# Back End II – Alishba (Simulation, Integration, Root Finding)

Run: `pip install -r requirements.txt` → `uvicorn backend.main:app --reload` → open http://127.0.0.1:8000/docs
Tests: `python -m pytest` · Error tables for the report: `python -m backend.error_tables --out docs/error_tables.md`

## Data format (agreed with Fiza)
`time` = minutes, equally spaced (5 min) · `level` = cm or %.
Cleaned CSV columns: `time,level`. Run real data: `python -m backend.real_data data/clean_tank1.csv 88`

## Endpoints (for Abubakar)
| Method | Path | Body / query | Returns |
|---|---|---|---|
| GET | `/simulate` | `?duration=1440&step=5` | `time, net_flow, level, percent` arrays (for graphs + tank animation) |
| POST | `/integrate` | `{time, values, method: "trapezoidal"\|"simpson13"\|"both", quantity: "total"\|"average"}` | `trapezoidal`, `simpson13` numbers |
| GET | `/integrate/simulated` | – | error tables: `volume_change`, `average_volume` |
| POST | `/root` | `{time, level, target, method: "bisection"\|"newton_raphson"\|"both", tol, start_hour}` | `crossings[]`: `bracket`, `direction` (rising/falling), `ivt`, `bisection{root, iterations, clock, history}`, `newton_raphson{…}` |
| GET | `/root/simulated` | `?tol=1e-6` | exact vs bisection vs Newton table + tolerance sweep |
| GET | `/error-tables` | – | all 4 tables |
| GET | `/real-data` | `?full=60.3&low=14.7&overflow=68.3&empty=0.7&include_readings=false` | Tank 1 results: `average_level`, `daily_average[]`, `fill_events[]`, `low_events[]`, `overflow_events[]`, `empty_events[]` (each with `actual_clock`, `bisection{clock, iterations}`, `newton_raphson{…}`), `daily_flows[]` (inflow / outflow cm per day); `readings` if asked |
| POST | `/scenario` | `{capacity, initial, pumps: [{start, end, rate}], base_use, peaks: [{center, height, width}], duration, step}` (all optional) | **Inflow/outflow model:** `time`, `inflow`, `outflow`, `level_exact`, `level_trapezoidal`, `level_simpson13`, `percent`, `events[]` (overflow / empty: `clock`, `ivt`, `bisection`, `newton_raphson`, `ends_clock`, `spilled_L` / `unmet_demand_L`), `summary{first_overflow, first_empty, ...}` |
| GET | `/scenario/default` | – | Same as `/scenario` for the ready example (overflow 05:59, empty 21:19) |
| GET | `/scenario/error-table` | – | Level error of Trapezoidal vs Simpson's 1/3 for steps 60 → 1 min |

## Real data (Tank 1)
- `field1` in the Mendeley files is the **distance from the sensor to the water surface** (it rises slowly as
  water is used and drops when the tank is refilled). We use **water level = 88 − field1** (cm).
- Cleaning (run once, offline): put the 13 Mendeley `.xlsx` files in `data/`, then `python -m backend.data_cleaning`
  → `data/tank1_clean.csv` (keeps 19–88 cm, 5-min median, fills gaps ≤ 15 min, longer gaps left empty)
  and `data/tank1_raw.csv` (valid raw readings, not committed).
- `/real-data`, interpolation and k-NN all read `data/tank1_clean.csv`.
- Report: `python -m backend.real_data data/tank1_clean.csv --raw data/tank1_raw.csv --full 60.3 --low 14.7 --interp lagrange --out docs/real_data_results.md`
- Thresholds sit between the sensor's 1-cm steps (60.3 / 14.7 cm). A threshold equal to a reading makes the level
  sit *on* it for hours, so the crossing time is not defined.

## Inflow / outflow model (`backend/scenario.py`) – the project problem
- Inflow = pump windows `[{start, end, rate}]` (minutes from midnight, L/min), every day.
- Outflow = `base_use` + smooth usage peaks `[{center, height, width}]` (L/min).
- Level V(t) = V0 + ∫(inflow − outflow) dt by Trapezoidal and Simpson's 1/3 (steps split where the pump switches),
  compared with the exact level. Kept between 0 and `capacity` (spills when full, dry when empty).
- Overflow: V(t) = capacity, empty: V(t) = 0 → 5-min scan + IVT, then Bisection and Newton-Raphson
  (slope = inflow − outflow). The end of a spill / dry spell is found with Bisection.
- Report: `python -m backend.scenario --out docs/scenario_results.md`
- Real data has only the level, so inflow / outflow per day is read from dh/dt (30-min central difference,
  Trapezoidal integral of the rising / falling part); overflow = brim (68.3 cm), empty = 0.7 cm.

## Simulator model
Net flow `q(t) = 1.5·sin(2πt/1440)` L/min, start 200 L, tank 1000 L, full alert 800 L, low alert 300 L.
Exact volume `V(t) = 200 + K(1 − cos(2πt/1440))`, `K = 1.5·1440/2π`, so exact integrals and exact full/low times are known.

## For Fiza
`find_crossing_times(..., level_fn=your_interpolation_fn)` and `real_data.analyse(..., level_fn=...)` accept your
Newton-Forward / Lagrange curve; Newton-Raphson then uses its numerical derivative. Add your router in `backend/main.py`.
