# Back End I – Real Data & Interpolation

Code: `backend/data_cleaning.py`, `backend/interpolation.py`, `backend/interpolation_tables.py`, `backend/routes_backend1.py`
Tests: `python -m pytest` · Tables for the report: `python -m backend.interpolation_tables --out docs/interpolation_results.txt`
(also refreshes `data/interpolation_tables.json`, which the API serves; takes ~1 min)

## Methods
- **Newton's Forward**: equally spaced points, forward difference table, starts at the reading just left of x.
- **Lagrange**: any spacing; we use the readings centred around x.
- Default 4 points. On real data 2–4 points is best; more points make Newton's Forward swing (Runge's phenomenon).
- Same points → same polynomial → same answer from both methods.

## Endpoints (for Abubakar)
| Method | Path | Body / query | Returns |
|---|---|---|---|
| POST | `/interpolate` | `{x_points, y_points, x: [...], method: "newton_forward"\|"lagrange"\|"both"}` | `newton_forward[]`, `lagrange[]`, `difference_table` |
| GET | `/interpolate/level` | `?at=2018-02-17 09:25:00` (or minutes) `&method=lagrange&n_points=4` | `level_cm`, `at_clock` – level of Tank 1 at any moment |
| GET | `/interpolate/error-tables` | – | `simulator`, `gap_size`, `number_of_points`, `worked_example` |

`/interpolate/level` returns 404 for a time outside the data or inside a long gap (no readings to interpolate from).

## Link with root finding
`python -m backend.real_data data/tank1_clean.csv --raw data/tank1_raw.csv --full 60.3 --low 14.7 --interp lagrange`
uses the Lagrange curve between readings (`make_level_function`) → results in `docs/real_data_results_lagrange.txt`.

## Still to do
k-NN forecast (`backend/ai_forecast.py`) and `/forecast`.
