# Back End II - Results on Real Tank 1 Data

Integration and Root Finding run on the **real Mendeley Tank 1 readings** (14 Feb - 3 Apr 2018),
after cleaning (`backend/data_cleaning.py`): water level = 88 - sensor distance (cm), one reading
every 5 minutes. The data has 15 continuous pieces (1037 hours in total);
long gaps are skipped, never guessed.

- **Full** = level rising past **60.3 cm**, **Low** = level falling past
  **14.7 cm**. These sit *between* the sensor's 1-cm steps; a threshold equal to a
  reading would make the level sit *on* it for hours, so the crossing time would not be defined.
- **Predicted** time = Bisection / Newton-Raphson on the 5-min readings (straight lines between them).
- **Actual** time = the raw sensor reading (about every 40 s) that really crossed the level.

## Main results

- **Average water level** over all data: 37.89 cm (Trapezoidal) vs 37.89 cm (Simpson's 1/3). The two rules agree to within 0.01 cm.
- **Tank became full 9 times.** Predicted times were on average **1.4 min** from the actual reading (worst 2.9 min).
- **Tank became low 9 times.** Average difference **1.9 min** (worst 3.6 min).
- **Bisection took about 23 iterations per event, Newton-Raphson about 2**, and both gave the same time.
- **Overflow (brim-full) 5 times, empty 1 time(s)**, found within 1.2 min on average of the raw readings (Table R5).
- **Inflow and outflow from the level:** about 503 cm in and 437 cm out over 35 days; 15 refill days (Table R6).

## Table R1 - When did the tank become FULL? (9 events)

Level rising past 60.3 cm.

| # | Actual (raw reading) | Bisection           | Bis. iters | Newton-Raphson      | NR iters | Actual - predicted (min) |
| - | -------------------- | ------------------- | ---------: | ------------------- | -------: | -----------------------: |
| 1 | 2018-02-17 10:11:06  | 2018-02-17 10:09:47 |         23 | 2018-02-17 10:09:48 |        2 |                    +1.30 |
| 2 | 2018-02-19 05:11:46  | 2018-02-19 05:10:04 |         23 | 2018-02-19 05:10:04 |        2 |                    +1.71 |
| 3 | 2018-03-08 11:40:22  | 2018-03-08 11:39:24 |         23 | 2018-03-08 11:39:25 |        2 |                    +0.97 |
| 4 | 2018-03-16 13:54:39  | 2018-03-16 13:54:49 |         23 | 2018-03-16 13:54:50 |        2 |                    -0.18 |
| 5 | 2018-03-25 15:20:16  | 2018-03-25 15:18:40 |         23 | 2018-03-25 15:18:40 |        2 |                    +1.59 |
| 6 | 2018-03-27 03:54:22  | 2018-03-27 03:56:02 |         23 | 2018-03-27 03:56:03 |        2 |                    -1.67 |
| 7 | 2018-03-29 08:05:18  | 2018-03-29 08:08:14 |         23 | 2018-03-29 08:08:15 |        2 |                    -2.95 |
| 8 | 2018-03-31 06:57:52  | 2018-03-31 06:56:48 |         23 | 2018-03-31 06:56:48 |        2 |                    +1.07 |
| 9 | 2018-04-02 12:00:43  | 2018-04-02 11:59:07 |         23 | 2018-04-02 11:59:07 |        2 |                    +1.59 |

**What this shows:** Predictions are within a few minutes of the real sensor readings. Small differences come from 5-min averaging and sensor jitter, not from the methods.

## Table R2 - When did the tank become LOW? (9 events)

Level falling past 14.7 cm.

| # | Actual (raw reading) | Bisection           | Bis. iters | Newton-Raphson      | NR iters | Actual - predicted (min) |
| - | -------------------- | ------------------- | ---------: | ------------------- | -------: | -----------------------: |
| 1 | 2018-02-24 23:41:39  | 2018-02-24 23:44:00 |         23 | 2018-02-24 23:44:00 |        2 |                    -2.35 |
| 2 | 2018-02-27 01:33:30  | 2018-02-27 01:34:00 |         23 | 2018-02-27 01:34:00 |        2 |                    -0.50 |
| 3 | 2018-03-06 05:21:10  | 2018-03-06 05:24:00 |         23 | 2018-03-06 05:24:00 |        2 |                    -2.82 |
| 4 | 2018-03-08 08:37:21  | 2018-03-08 08:39:00 |         23 | 2018-03-08 08:39:00 |        2 |                    -1.65 |
| 5 | 2018-03-13 05:40:43  | 2018-03-13 05:39:00 |         23 | 2018-03-13 05:39:00 |        2 |                    +1.73 |
| 6 | 2018-03-15 06:06:39  | 2018-03-15 06:04:00 |         23 | 2018-03-15 06:04:00 |        2 |                    +2.65 |
| 7 | 2018-03-16 09:29:58  | 2018-03-16 09:29:00 |         23 | 2018-03-16 09:29:00 |        2 |                    +0.98 |
| 8 | 2018-03-23 04:43:16  | 2018-03-23 04:44:00 |         23 | 2018-03-23 04:44:00 |        2 |                    -0.73 |
| 9 | 2018-03-24 07:52:34  | 2018-03-24 07:49:00 |         23 | 2018-03-24 07:49:00 |        2 |                    +3.57 |

**What this shows:** Same accuracy for draining. Negative = the raw sensor crossed a little *before* the prediction.

## Table R3 - Average water level per day

Average = (1/T) * integral of level dt, for each day with at least 90% of the day covered (cm).

| Day        | Hours of data | Trapezoidal (cm) | Simpson 1/3 (cm) | Difference (cm) |
| ---------- | ------------: | ---------------: | ---------------: | --------------: |
| 2018-02-19 |          23.5 |            58.30 |            58.30 |        6.80e-03 |
| 2018-02-21 |          23.9 |            43.26 |            43.26 |        5.81e-04 |
| 2018-02-22 |          23.9 |            35.21 |            35.21 |        4.07e-03 |
| 2018-02-23 |          23.9 |            27.36 |            27.35 |        5.81e-03 |
| 2018-02-24 |          23.9 |            18.02 |            18.02 |        5.81e-04 |
| 2018-02-25 |          23.9 |            10.14 |            10.13 |        1.16e-03 |
| 2018-02-26 |          23.9 |             8.90 |             8.90 |        3.48e-03 |
| 2018-02-27 |          23.9 |            10.76 |            10.76 |        2.32e-03 |
| 2018-02-28 |          23.9 |            29.69 |            29.69 |        1.74e-03 |
| 2018-03-01 |          23.9 |            44.81 |            44.81 |        5.81e-04 |
| 2018-03-02 |          23.5 |            36.49 |            36.49 |               0 |
| 2018-03-03 |          23.9 |            38.52 |            38.52 |        1.74e-03 |
| 2018-03-04 |          23.9 |            35.48 |            35.48 |        2.32e-03 |
| 2018-03-05 |          23.9 |            22.80 |            22.80 |        5.81e-03 |
| 2018-03-06 |          23.9 |            11.30 |            11.29 |        5.81e-03 |
| 2018-03-07 |          23.9 |            22.24 |            22.24 |        1.74e-03 |
| 2018-03-08 |          23.9 |            43.86 |            43.86 |        1.74e-03 |
| 2018-03-09 |          23.9 |            55.35 |            55.35 |        1.74e-03 |
| 2018-03-10 |          23.9 |            40.81 |            40.80 |        6.39e-03 |
| 2018-03-11 |          23.9 |            35.65 |            35.65 |               0 |
| 2018-03-14 |          22.4 |            24.08 |            24.08 |        3.10e-03 |
| 2018-03-15 |          23.9 |            23.58 |            23.55 |           0.034 |
| 2018-03-16 |          23.9 |            38.86 |            38.87 |        3.77e-03 |
| 2018-03-17 |          23.9 |            55.83 |            55.83 |        5.81e-04 |
| 2018-03-18 |          23.9 |            42.10 |            42.10 |        5.81e-04 |
| 2018-03-19 |          23.9 |            43.10 |            43.09 |        3.48e-03 |
| 2018-03-20 |          23.9 |            42.10 |            42.10 |        4.65e-03 |
| 2018-03-21 |          23.2 |            31.59 |            31.59 |        4.80e-03 |
| 2018-03-23 |          23.9 |            19.01 |            19.01 |        3.19e-03 |
| 2018-03-24 |          23.9 |            14.55 |            14.55 |        1.74e-03 |
| 2018-03-25 |          23.9 |            40.46 |            40.46 |        1.74e-03 |
| 2018-03-26 |          23.9 |            46.05 |            46.02 |           0.030 |
| 2018-03-27 |          23.9 |            62.72 |            62.74 |           0.024 |
| 2018-03-28 |          23.9 |            64.28 |            64.28 |        5.81e-04 |
| 2018-03-31 |          23.9 |            65.39 |            65.39 |        1.16e-03 |

**What this shows:** On 5-min real data both rules give practically the same daily average, so either can be used. Simpson's advantage shows on smooth curves with fewer readings (see error_tables.md).

## Table R4 - Straight lines vs Lagrange curve between readings

Same events, but root finding uses a smooth Lagrange curve (4 points) between the 5-min readings instead of straight lines.

| Event | Mean diff, straight (min) | Mean diff, Lagrange (min) | Newton iters, straight | Newton iters, Lagrange |
| ----- | ------------------------: | ------------------------: | ---------------------: | ---------------------: |
| Full  |                      1.45 |                      1.41 |                    2.0 |                    3.7 |
| Low   |                      1.89 |                      1.93 |                    2.0 |                    4.0 |

**What this shows:** Accuracy is about the same. On straight lines Newton-Raphson lands on the root in its first step (the line *is* its own tangent) and the second step only confirms it; on a curve it needs a few real iterations, as in theory.

## Table R5 - Overflow and empty on the real tank (5 + 1 events)

The highest level the sensor can see is 69 cm (sensor 19 cm above the water), i.e. the tank is brim-full: **overflow** = level rising past **68.3 cm**. **Empty** = level falling past **0.7 cm** (the lowest level in the data).

| # | Actual (raw reading) | Bisection           | Bis. iters | Newton-Raphson      | NR iters | Actual - predicted (min) |
| - | -------------------- | ------------------- | ---------: | ------------------- | -------: | -----------------------: |
| 1 | 2018-03-08 11:48:57  | 2018-03-08 11:49:00 |         23 | 2018-03-08 11:49:00 |        2 |                    -0.05 |
| 2 | 2018-03-25 15:26:43  | 2018-03-25 15:26:43 |         23 | 2018-03-25 15:26:43 |        2 |                    +0.01 |
| 3 | 2018-03-27 03:54:22  | 2018-03-27 03:57:22 |         23 | 2018-03-27 03:57:23 |        2 |                    -3.00 |
| 4 | 2018-03-31 07:06:16  | 2018-03-31 07:06:20 |         23 | 2018-03-31 07:06:20 |        2 |                    -0.05 |
| 5 | 2018-04-02 12:08:28  | 2018-04-02 12:09:00 |         23 | 2018-04-02 12:09:00 |        2 |                    -0.53 |
| 6 | 2018-02-26 12:30:13  | 2018-02-26 12:34:00 |         23 | 2018-02-26 12:34:00 |        2 |                    -3.78 |

**What this shows:** Rows 1-5 are overflow moments (the refill pump kept running at the brim), the rest empty moments. The same IVT + Bisection / Newton-Raphson steps find them within minutes of the raw readings.

## Table R6 - Inflow and outflow per day (from the level)

The dataset has only the level, so the flow is read from how fast the level changes: rate dh/dt by a central difference over 30 min; **inflow** = Trapezoidal integral of the rising part, **outflow** = of the falling part (cm of water). Net = inflow - outflow, which matches the change in level.

| Day        | Hours | Inflow (cm) | Outflow (cm) | Net (cm) | Level change (cm) | Peak inflow (cm/min) | Refill day |
| ---------- | ----: | ----------: | -----------: | -------: | ----------------: | -------------------: | ---------- |
| 2018-02-19 |  23.5 |        14.5 |         11.7 |     +2.9 |              +2.5 |                 0.40 | yes        |
| 2018-02-21 |  23.9 |         4.0 |         12.1 |     -8.1 |              -8.0 |                 0.07 |            |
| 2018-02-22 |  23.9 |         2.5 |         10.5 |     -8.0 |              -8.0 |                 0.03 |            |
| 2018-02-23 |  23.9 |         2.1 |         10.1 |     -8.0 |              -8.0 |                 0.03 |            |
| 2018-02-24 |  23.9 |         1.7 |         12.6 |    -10.9 |             -11.0 |                 0.03 |            |
| 2018-02-25 |  23.9 |         3.2 |         10.2 |     -7.0 |              -7.0 |                 0.03 |            |
| 2018-02-26 |  23.9 |        17.5 |          9.5 |     +8.0 |              +8.0 |                 0.50 | yes        |
| 2018-02-27 |  23.9 |         0.4 |          7.4 |     -7.0 |              -7.0 |                 0.03 |            |
| 2018-02-28 |  23.9 |        52.0 |         10.0 |    +42.0 |             +42.0 |                 0.97 | yes        |
| 2018-03-01 |  23.9 |         1.5 |          9.5 |     -8.0 |              -8.0 |                 0.03 |            |
| 2018-03-02 |  23.5 |         0.3 |          8.3 |     -8.0 |              -8.0 |                 0.03 |            |
| 2018-03-03 |  23.9 |        17.4 |         10.4 |     +7.0 |              +7.0 |                 0.53 | yes        |
| 2018-03-04 |  23.9 |         0.6 |          9.6 |     -9.0 |              -9.0 |                 0.03 |            |
| 2018-03-05 |  23.9 |         2.0 |         14.8 |    -12.8 |             -13.0 |                 0.07 |            |
| 2018-03-06 |  23.9 |         3.2 |         15.0 |    -11.8 |             -12.0 |                 0.03 |            |
| 2018-03-07 |  23.9 |        29.5 |         12.9 |    +16.6 |             +16.0 |                 0.52 | yes        |
| 2018-03-08 |  23.9 |        56.2 |         14.2 |    +42.0 |             +42.0 |                 0.93 | yes        |
| 2018-03-09 |  23.9 |         1.0 |         17.0 |    -16.0 |             -16.0 |                 0.03 |            |
| 2018-03-10 |  23.9 |         1.1 |         14.1 |    -13.0 |             -13.0 |                 0.03 |            |
| 2018-03-11 |  23.9 |         4.5 |          9.5 |     -5.0 |              -5.0 |                 0.17 |            |
| 2018-03-14 |  22.4 |        32.6 |         16.9 |    +15.8 |             +16.0 |                 0.58 | yes        |
| 2018-03-15 |  23.9 |        23.5 |         20.9 |     +2.7 |              +3.0 |                 0.47 | yes        |
| 2018-03-16 |  23.9 |        55.8 |         15.3 |    +40.4 |             +40.0 |                 0.95 | yes        |
| 2018-03-17 |  23.9 |         1.2 |         14.2 |    -13.0 |             -13.0 |                 0.03 |            |
| 2018-03-18 |  23.9 |         2.0 |         14.0 |    -12.0 |             -12.0 |                 0.07 |            |
| 2018-03-19 |  23.9 |        22.2 |          9.2 |    +13.0 |             +13.0 |                 0.53 | yes        |
| 2018-03-20 |  23.9 |         0.8 |         17.8 |    -17.0 |             -17.0 |                 0.03 |            |
| 2018-03-21 |  23.2 |         0.0 |          7.0 |     -7.0 |              -7.0 |                 0.00 |            |
| 2018-03-23 |  23.9 |        17.2 |         13.2 |     +4.0 |              +4.0 |                 0.53 | yes        |
| 2018-03-24 |  23.9 |         0.8 |         11.8 |    -11.0 |             -11.0 |                 0.03 |            |
| 2018-03-25 |  23.9 |        66.0 |          8.0 |    +58.0 |             +58.0 |                 0.97 | yes        |
| 2018-03-26 |  23.9 |        15.5 |         44.1 |    -28.7 |             -28.0 |                 0.25 | yes        |
| 2018-03-27 |  23.9 |        37.0 |         12.3 |    +24.7 |             +24.5 |                 1.00 | yes        |
| 2018-03-28 |  23.9 |         0.2 |          2.2 |     -2.0 |              -2.0 |                 0.02 |            |
| 2018-03-31 |  23.9 |        13.0 |          1.0 |    +12.0 |             +12.0 |                 0.43 | yes        |

**What this shows:** Over these days about 503 cm of water came in and 437 cm went out. 15 days had a refill (inflow of 10 cm or more); on other days the tank only drains slowly (about 11.2 cm per day). This is the real-data version of inflow minus outflow.

*Generated by `python -m backend.real_data data/tank1_clean.csv --raw data/tank1_raw.csv --full 60.3 --low 14.7 --interp lagrange --out docs/real_data_results.md`*
