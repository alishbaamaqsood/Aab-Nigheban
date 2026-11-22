# AI Forecast - Which Model Predicts the Tank Level Best?

**Task:** looking at the last 6 hours of readings, predict the Tank 1 water level **30 min, 1 h, 2 h,
3 h and 6 h ahead**.

- **Features** (what the model sees): current level; how much the level changed in the last 30 min,
  1 h, 3 h and 6 h; hour of the day.
- **Compared:** 2 **baseline** methods (no learning) and 4 **ML** models, each with several settings:

| Type | Method | Idea |
| ---- | ------ | ---- |
| Baseline | Naive forecast | "The level stays where it is now." Every ML model must beat this. |
| Baseline | Linear trend | Continue the slope of the last 30-120 min. |
| ML | **k-Nearest Neighbours (k-NN)** | Find the k most similar past moments, take the median of what happened next. |
| ML | Ridge regression | A linear formula of the features, with weights kept small. |
| ML | Random Forest | 200 decision trees, averaged (scikit-learn). |
| ML | Gradient Boosting | Trees built one after another, each fixing the last one's errors (scikit-learn). |

- **Fair test (split by time, never shuffled):** first 30 days for training, of which
  the last 7 days are **validation** (used to choose the model); the remaining days
  (from 2018-03-16 10:52) are the **test**, scored once and never used to choose.
- **Error** = mean absolute error (MAE) in cm. **Accuracy** = % of forecasts within ±2 cm.

## Main results

- **Chosen model: k-NN (k = 320, median)**, the best on validation (the method named in the proposal also turned out best).
- **25.7% lower error than the naive forecast on validation, 3.8% lower on test.**
- **Biggest gain 6 hours ahead:** error 5.25 → 4.92 cm, forecasts within ±2 cm 60% → 65%.
- **30 min ahead nothing beats "no change"**: the level hardly moves in 30 minutes, so the model uses the naive forecast there (λ = 0).
- **Random Forest and Gradient Boosting did worse than k-NN on validation.** With only 30 days of data, flexible tree models can fit the training days too closely (overfitting); k-NN with a large k averages over many similar moments and stays steadier.

## Table F1 - Best setting of each method

Each method's best version (lowest validation error). Lower error is better.

| Rank | Type     | Method (best setting)                  | Validation error (cm) | Test error (cm) | Test accuracy (±2 cm) |
| ---: | -------- | -------------------------------------- | --------------------: | --------------: | --------------------: |
|    1 | ML       | k-NN (k=320, median), lambda=0/1/1/1/1 |                 1.073 |           2.330 |                 85.7% |
|    2 | Baseline | Naive forecast                         |                 1.444 |           2.422 |                 83.0% |
|    3 | ML       | Random Forest (200 trees)              |                 1.674 |           2.362 |                 79.4% |
|    4 | ML       | Ridge regression                       |                 1.816 |           2.975 |                 66.5% |
|    5 | ML       | Gradient Boosting                      |                 1.941 |           2.675 |                 74.8% |
|    6 | Baseline | Linear trend                           |                 2.104 |           2.998 |                 75.2% |

**What this shows:** k-NN is clearly best on validation. On the test days all methods are closer together, because the test days had more sudden refills (6 in 18 days vs 3 in 30 training days), which no method can see coming.

## Table F2 - Chosen k-NN vs naive forecast, by horizon (test days)

How far ahead the forecast is, and how much better the chosen model is there.

| Ahead  | Naive error (cm) | k-NN error (cm) | Better by | Naive accuracy (±2 cm) | k-NN accuracy (±2 cm) |
| ------ | ---------------: | --------------: | --------: | ---------------------: | --------------------: |
| 30 min |            0.611 |           0.611 |     +0.0% |                  96.0% |                 96.0% |
| 1 h    |            1.124 |           1.138 |     -1.3% |                  93.1% |                 93.9% |
| 2 h    |            2.104 |           2.073 |     +1.4% |                  86.1% |                 88.7% |
| 3 h    |            3.024 |           2.910 |     +3.8% |                  79.2% |                 84.9% |
| 6 h    |            5.245 |           4.919 |     +6.2% |                  60.4% |                 65.1% |

**What this shows:** The further ahead, the more k-NN helps. Very short forecasts are already almost perfect with "no change".

## Table F3 - Every model and setting tried

All 34 versions, sorted by validation error. λ (lambda) = how much of the k-NN change is used at each horizon (0 = naive, 1 = full k-NN), tuned on validation. Last columns: test error (cm) at each horizon.

| Model                                                   | Type     | Validation |  Test | Accuracy | 30 min |  1 h |  2 h |  3 h |  6 h |
| ------------------------------------------------------- | -------- | ---------: | ----: | -------: | -----: | ---: | ---: | ---: | ---: |
| **Shrunk k-NN (k=320, median), lambda=0/1/1/1/1**       | ML       |      1.073 | 2.330 |    85.7% |   0.61 | 1.14 | 2.07 | 2.91 | 4.92 |
| k-NN (k=320, median)                                    | ML       |      1.073 | 2.332 |    85.7% |   0.62 | 1.14 | 2.07 | 2.91 | 4.92 |
| Shrunk k-NN (k=160, median), lambda=0/1/1/1/1           | ML       |      1.085 | 2.321 |    85.6% |   0.61 | 1.14 | 2.10 | 2.93 | 4.82 |
| k-NN (k=160, median)                                    | ML       |      1.085 | 2.323 |    85.6% |   0.62 | 1.14 | 2.10 | 2.93 | 4.82 |
| Shrunk k-NN (k=80, median), lambda=0/1/1/1/1            | ML       |      1.115 | 2.349 |    85.0% |   0.61 | 1.16 | 2.11 | 2.94 | 4.92 |
| k-NN (k=80, median)                                     | ML       |      1.116 | 2.355 |    85.0% |   0.64 | 1.16 | 2.11 | 2.94 | 4.92 |
| Shrunk k-NN (k=40, median), lambda=0/1/1/1/1            | ML       |      1.149 | 2.390 |    83.7% |   0.61 | 1.16 | 2.16 | 2.98 | 5.04 |
| k-NN (k=40, median)                                     | ML       |      1.153 | 2.398 |    83.7% |   0.65 | 1.16 | 2.16 | 2.98 | 5.04 |
| Shrunk k-NN (k=20, median), lambda=0/0.5/0.75/0.75/0.75 | ML       |      1.232 | 2.388 |    81.1% |   0.61 | 1.21 | 2.23 | 2.99 | 4.90 |
| k-NN (k=20, median)                                     | ML       |      1.258 | 2.496 |    81.6% |   0.66 | 1.30 | 2.30 | 3.09 | 5.13 |
| Shrunk k-NN (k=10, median), lambda=0/0/0.5/0.75/0.5     | ML       |      1.280 | 2.351 |    82.2% |   0.61 | 1.12 | 2.16 | 3.01 | 4.85 |
| Shrunk k-NN (k=320, mean), lambda=0/0/0.75/0.75/1       | ML       |      1.293 | 2.309 |    81.1% |   0.61 | 1.12 | 2.11 | 2.91 | 4.79 |
| k-NN (k=320, mean)                                      | ML       |      1.317 | 2.356 |    81.1% |   0.70 | 1.22 | 2.13 | 2.94 | 4.79 |
| Shrunk k-NN (k=10, mean), lambda=0/0/0.5/0.5/0.5        | ML       |      1.319 | 2.327 |    82.1% |   0.61 | 1.12 | 2.15 | 2.93 | 4.82 |
| Shrunk k-NN (k=160, mean), lambda=0/0/0.5/0.75/1        | ML       |      1.319 | 2.309 |    81.5% |   0.61 | 1.12 | 2.10 | 2.92 | 4.79 |
| Shrunk k-NN (k=40, mean), lambda=0/0/0.25/0.5/0.75      | ML       |      1.323 | 2.328 |    81.8% |   0.61 | 1.12 | 2.13 | 2.96 | 4.81 |
| Shrunk k-NN (k=20, mean), lambda=0/0/0.5/0.5/0.5        | ML       |      1.327 | 2.345 |    81.4% |   0.61 | 1.12 | 2.18 | 2.98 | 4.83 |
| Shrunk k-NN (k=80, mean), lambda=0/0/0.25/0.5/0.75      | ML       |      1.327 | 2.313 |    82.0% |   0.61 | 1.12 | 2.11 | 2.95 | 4.77 |
| k-NN (k=160, mean)                                      | ML       |      1.364 | 2.359 |    80.7% |   0.70 | 1.21 | 2.14 | 2.95 | 4.79 |
| k-NN (k=10, median)                                     | ML       |      1.372 | 2.604 |    79.2% |   0.75 | 1.42 | 2.39 | 3.15 | 5.30 |
| k-NN (k=80, mean)                                       | ML       |      1.409 | 2.411 |    79.9% |   0.71 | 1.25 | 2.22 | 3.02 | 4.86 |
| k-NN (k=40, mean)                                       | ML       |      1.427 | 2.490 |    78.3% |   0.74 | 1.33 | 2.31 | 3.08 | 4.98 |
| Naive forecast (baseline)                               | Baseline |      1.444 | 2.422 |    83.0% |   0.61 | 1.12 | 2.10 | 3.02 | 5.25 |
| k-NN (k=20, mean)                                       | ML       |      1.455 | 2.581 |    76.7% |   0.79 | 1.43 | 2.41 | 3.18 | 5.10 |
| k-NN (k=10, mean)                                       | ML       |      1.473 | 2.601 |    76.1% |   0.83 | 1.45 | 2.38 | 3.16 | 5.18 |
| Random Forest (200 trees)                               | ML       |      1.674 | 2.362 |    79.4% |   0.72 | 1.26 | 2.14 | 2.88 | 4.81 |
| Ridge regression (alpha=100)                            | ML       |      1.816 | 2.975 |    66.5% |   0.82 | 1.44 | 2.65 | 3.76 | 6.20 |
| Ridge regression (alpha=10)                             | ML       |      1.833 | 2.990 |    66.2% |   0.83 | 1.45 | 2.67 | 3.77 | 6.22 |
| Ridge regression (alpha=1)                              | ML       |      1.835 | 2.992 |    66.2% |   0.83 | 1.46 | 2.67 | 3.78 | 6.23 |
| Ridge regression (alpha=0.1)                            | ML       |      1.836 | 2.992 |    66.2% |   0.83 | 1.46 | 2.67 | 3.78 | 6.23 |
| Gradient Boosting                                       | ML       |      1.941 | 2.675 |    74.8% |   0.85 | 1.54 | 2.44 | 3.28 | 5.26 |
| Linear trend, last 120 min (baseline)                   | Baseline |      2.104 | 2.998 |    75.2% |   0.82 | 1.45 | 2.64 | 3.78 | 6.30 |
| Linear trend, last 60 min (baseline)                    | Baseline |      2.257 | 3.056 |    75.2% |   0.79 | 1.39 | 2.67 | 3.83 | 6.59 |
| Linear trend, last 30 min (baseline)                    | Baseline |      2.774 | 3.322 |    74.0% |   0.81 | 1.53 | 2.89 | 4.18 | 7.19 |

**What this shows:** Median works better than mean for k-NN (it ignores rare jumps), and a larger k is steadier. Raw 5-min readings and "same time yesterday" features were also tried during development and did worse on validation, so they were left out.

*Generated by `python -m backend.forecast_tables --out docs/forecast_results.md` (add `--from-json` to reuse the saved results instead of retraining, ~1 min)*
