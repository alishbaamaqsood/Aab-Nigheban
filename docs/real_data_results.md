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

**What this shows:** Accuracy is about the same. On straight lines Newton-Raphson lands on the root in one step (the line *is* its own tangent); on a curve it needs a few real iterations, as in theory.

*Generated by `python -m backend.real_data data/tank1_clean.csv --raw data/tank1_raw.csv --full 60.3 --low 14.7 --interp lagrange --out docs/real_data_results.md`*
