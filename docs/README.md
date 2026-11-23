# AquaGuard - Results & Docs

Start here. Each report opens with what it shows and its main results, then the tables.

## Results (for the report and viva)

| File | Topic | Key result |
| ---- | ----- | ---------- |
| [scenario_results.md](scenario_results.md) | **The project problem:** level from inflow & outflow, when the tank overflows / runs empty | Overflow at 05:59 (721 L spilled), empty at 21:19; Simpson's error 3×10⁻⁵ L |
| [error_tables.md](error_tables.md) | Integration & Root Finding on the **simulated tank** (exact answers known) | Simpson's 1/3 far more accurate than Trapezoidal; Newton-Raphson 4 iterations vs Bisection 26 |
| [real_data_results.md](real_data_results.md) | Integration & Root Finding on the **real Tank 1 data** | Full/low and overflow/empty times within minutes of the real readings; daily inflow / outflow |
| [interpolation_results.md](interpolation_results.md) | Newton's Forward vs Lagrange | 2-4 points best on real data; too many points → Runge's phenomenon |
| [forecast_results.md](forecast_results.md) | AI forecast: 2 baselines vs 4 ML models | k-NN chosen: 25.7% lower error than the naive forecast on validation |

## API docs (for the front end)

| File | Endpoints |
| ---- | --------- |
| [backend1_api.md](backend1_api.md) | `/interpolate`, `/interpolate/level`, `/forecast`, ... (real data, interpolation, AI) |
| [backend2_api.md](backend2_api.md) | `/scenario`, `/simulate`, `/integrate`, `/root`, `/real-data`, ... (inflow/outflow, simulation, integration, root finding) |

## Re-generate the reports

```bash
python -m backend.scenario --out docs/scenario_results.md
python -m backend.error_tables --out docs/error_tables.md
python -m backend.real_data data/tank1_clean.csv --raw data/tank1_raw.csv --full 60.3 --low 14.7 --interp lagrange --out docs/real_data_results.md
python -m backend.interpolation_tables --out docs/interpolation_results.md   # ~1 min (or --from-json)
python -m backend.forecast_tables --out docs/forecast_results.md           # ~1 min (or --from-json)
```
