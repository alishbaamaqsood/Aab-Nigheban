# Back End II – Alishba (Simulation, Integration, Root Finding)

Run: `pip install -r requirements.txt` → `uvicorn backend.main:app --reload` → open http://127.0.0.1:8000/docs
Tests: `python -m pytest` · Error tables for the report: `python -m backend.error_tables` (saved copy: `docs/error_tables.txt`)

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

## Simulator model
Net flow `q(t) = 1.5·sin(2πt/1440)` L/min, start 200 L, tank 1000 L, full alert 800 L, low alert 300 L.
Exact volume `V(t) = 200 + K(1 − cos(2πt/1440))`, `K = 1.5·1440/2π`, so exact integrals and exact full/low times are known.

## For Fiza
`find_crossing_times(..., level_fn=your_interpolation_fn)` and `real_data.analyse(..., level_fn=...)` accept your
Newton-Forward / Lagrange curve; Newton-Raphson then uses its numerical derivative. Add your router in `backend/main.py`.
