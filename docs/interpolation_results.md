# Interpolation - Newton's Forward vs Lagrange

**Interpolation** estimates the tank level *between* two readings (for example at 09:25:00 when
readings exist only at 09:22:30 and 09:27:30) and rebuilds missing readings.

- **Newton's Forward** needs equally spaced readings. It builds a forward-difference table and uses
  the reading just *left* of x plus the next ones to the right.
- **Lagrange** works with any spacing. We use the readings *centred* around x (2 left, 2 right).
- Through the same n points there is only **one** polynomial, so both methods give the same answer on
  the same points. They differ in how it is computed and which points are natural for each.

**How the error is measured:** on the simulator the exact curve is known. On real data we *hide*
some real readings, estimate them from the others, and compare with the hidden true value.

## Main results

- **Smooth curve (simulator): more points = much smaller error**, and Lagrange beats Newton's Forward with the same number of points, because its points sit on both sides of x.
- **Real data: 2-4 points is best.** Rebuilding 5-min readings from 10-min data gives a mean error of only 0.13 cm (Lagrange); from 60-min data 0.33 cm.
- **Too many points hurts (Runge's phenomenon):** Newton's Forward error grows from 0.25 cm (4 points) to 1.46 cm (10 points).
- **Same points, same answer:** Newton's Forward on centred points = Lagrange exactly (worked example: both 19.2812 cm).

## Table I1 - Simulator (exact curve known)

Volume sampled every 60 min, estimated every 5 min in between, compared with the exact volume. Mean absolute error in litres.

| Points used | Newton's Forward error (L) | Lagrange error (L) |
| ----------- | -------------------------: | -----------------: |
| 2           |                      1.356 |              1.356 |
| 3           |                      0.178 |              0.178 |
| 4           |                      0.028 |              0.018 |
| 6           |                   9.12e-04 |           3.34e-04 |
| 8           |                   3.44e-05 |           7.82e-06 |
| 10          |                   1.44e-06 |           2.10e-07 |

**What this shows:** On a smooth curve every extra point helps a lot. Lagrange is more accurate because x sits in the middle of its points; Newton's Forward uses points only on one side.

## Table I2 - Real Tank 1: rebuilding hidden readings (4 points)

Keep only every 2nd / 3rd / 6th / 12th reading, hide the rest, estimate them, compare. Mean absolute error in cm (RMSE also given; it weighs big misses more).

| Data every | Readings hidden | Straight line (2 pts) | Newton's Forward | Lagrange | NF RMSE | Lagrange RMSE |
| ---------- | --------------: | --------------------: | ---------------: | -------: | ------: | ------------: |
| 10 min     |            6220 |                 0.116 |            0.148 |    0.127 |   0.494 |         0.493 |
| 15 min     |            8290 |                 0.134 |            0.175 |    0.147 |   0.574 |         0.556 |
| 30 min     |           10335 |                 0.189 |            0.246 |    0.203 |   0.800 |         0.744 |
| 60 min     |           11308 |                 0.309 |            0.412 |    0.331 |   1.212 |         0.971 |

**What this shows:** Bigger gaps give bigger errors. Real readings move in 1-cm steps and jump at refills, so a straight line is already about as good as a curve. Lagrange stays close to it; Newton's Forward is a bit worse because all its points are on one side.

## Table I3 - Real Tank 1: how many points to use? (30-min data)

Mean absolute error in cm when the polynomial uses more and more readings.

| Points used | Newton's Forward | Lagrange | Newton's Forward on centred points |
| ----------- | ---------------: | -------: | ---------------------------------: |
| 2           |            0.189 |    0.189 |                              0.189 |
| 3           |            0.211 |    0.211 |                              0.211 |
| 4           |            0.246 |    0.203 |                              0.203 |
| 6           |            0.364 |    0.212 |                              0.212 |
| 8           |            0.651 |    0.220 |                              0.220 |
| 10          |            1.463 |    0.232 |                              0.232 |

**What this shows:** Newton's Forward error grows quickly with more points: a high-degree polynomial swings away from the data on the far side (Runge's phenomenon). The last two columns are identical: same points, same polynomial, same answer.

## Worked example - level at 2018-02-17 09:25:00 during a refill

Four real readings (5 min apart, so h = 5 min). Estimate the level at t = 4595 min, which lies between the first two readings, so p = (x - x0)/h = 0.5.

| Time                | t (min) | Level y (cm) |
| ------------------- | ------: | -----------: |
| 2018-02-17 09:22:30 |  4592.5 |        17.00 |
| 2018-02-17 09:27:30 |  4597.5 |        21.50 |
| 2018-02-17 09:32:30 |  4602.5 |        26.00 |
| 2018-02-17 09:37:30 |  4607.5 |        31.00 |

**Forward difference table:**

| Row  |    y0 |    y1 |    y2 |    y3 |
| ---- | ----: | ----: | ----: | ----: |
| Δ^0y | 17.00 | 21.50 | 26.00 | 31.00 |
| Δ^1y |  4.50 |  4.50 |  5.00 |       |
| Δ^2y |  0.00 |  0.50 |       |       |
| Δ^3y |  0.50 |       |       |       |

| Method           | Estimate (cm) |
| ---------------- | ------------: |
| Newton's Forward |       19.2812 |
| Lagrange         |       19.2812 |
| Straight line    |       19.2500 |

**What this shows:** Newton: y = y0 + pΔy0 + p(p-1)/2!·Δ²y0 + p(p-1)(p-2)/3!·Δ³y0. Both methods agree, as they use the same 4 points. This example can be checked by hand for the report.

*Generated by `python -m backend.interpolation_tables --out docs/interpolation_results.md` (add `--from-json` to reuse the saved tables instead of recomputing, ~1 min)*
