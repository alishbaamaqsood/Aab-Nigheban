# آب نگہبان

React + Vite dashboard for the water-tank numerical computing project. The attached project's Gaussian demand model, cleaned tank readings, interpolation tables, and trained-model benchmark results are reused in the frontend.

## Demo and backend switch

- `src/config.js`: `USE_MOCK = true` runs independently, with a 300 ms simulated request delay.
- Set `USE_MOCK = false` and configure `VITE_API_BASE` to connect the supplied FastAPI server (default `http://127.0.0.1:8000`). That server must allow the frontend origin through CORS.
- All UI requests go through `src/api.js`. No components import mock data.
- The host manages the development server. `pnpm build` verifies the production bundle.

## Numerical behavior

The browser simulator uses Gaussian demand peaks and piecewise pump schedules from `backend/scenario.py`. Pump discontinuities are split before integration. A 0.25-minute Simpson reference drives bounded `level_exact`, overflow/empty detection, and spilled/unmet volume. Display estimates use the requested 5-minute Trapezoidal and Simpson rules. Bisection and Newton iterations are computed in-browser, so iteration counts may differ from the supplied backend's reference counts.

Methods Lab integration shapes illustrate the selected rule; reference error tables use the original backend benchmarks. Root search operates on piecewise-linear sampled levels, for which Newton converges quickly. Newton Forward assumes evenly spaced interpolation points.

The real replay uses 12,464 valid rows from the supplied cleaned CSV; event records and reference benchmarks are sample API responses based on the project report. Replay flow rates are estimated from level differences, not independently measured inflow/outflow. The two real-data average estimates in mock mode use the trapezoidal time-weighted mean.

Forecasts in mock mode are illustrative, not trained-model inference. The forecast envelope is a ±2 cm visual guide, not a statistical confidence interval. Model validation/test benchmarks are imported from the attached project's `forecast_model.json`.

## Team

Fiza Khan (team lead), Alishba Maqsood Alam, M. Abubakar Afzal.

Dataset: https://data.mendeley.com/datasets/s6tt6j22p9/2
