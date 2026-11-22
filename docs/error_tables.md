# Back End II - Error Tables (Simulated Tank)

These tables test **Integration** (Trapezoidal, Simpson's 1/3) and **Root Finding** (Bisection,
Newton-Raphson) on the **simulated tank**, where the exact answer is known from a formula. So every
error below is the *true* error.

**Simulated tank:** net flow q(t) = 1.5·sin(2πt/1440) L/min (fills by day, drains by
night), starts at 200 L, size 1000 L, "full" alert at 800 L,
"low" alert at 300 L. Time t is in minutes from midnight; h is the step size.

## Main results

- **Simpson's 1/3 is far more accurate than Trapezoidal.** With readings every 5 min its error is 8.65e-07 L, against 0.027 L for Trapezoidal.
- **Halving the step:** Trapezoidal error drops ~4x (order 2), Simpson's ~16x (order 4), exactly as theory says.
- **Tank becomes full at 09:13.** Bisection needed 26 iterations, Newton-Raphson only 4, for the same accuracy.
- **Newton-Raphson barely needs more steps for tighter tolerance**, Bisection needs about 3-4 more for every 10x tighter tolerance.

## Table 1 - Water gained while filling (00:00-12:00)

Integral of net flow from t = 0 to 720 min. **Exact answer = 687.549354 L.**

| Step h (min) | Intervals n | Trapezoidal (L) | Trap. error | Trap. order | Simpson 1/3 (L) | Simp. error | Simp. order |
| ------------ | ----------: | --------------: | ----------: | ----------: | --------------: | ----------: | ----------: |
| 240          |           3 |      623.538291 |      64.011 |           – |               – |           – |           – |
| 120          |           6 |      671.769145 |      15.780 |        2.02 |      687.846097 |       0.297 |           – |
| 60           |          12 |      683.617870 |       3.931 |        2.00 |      687.567445 |       0.018 |        4.04 |
| 30           |          24 |      686.567326 |       0.982 |        2.00 |      687.550478 |       0.001 |        4.01 |
| 15           |          48 |      687.303900 |       0.245 |        2.00 |      687.549424 |    7.01e-05 |        4.00 |
| 5            |         144 |      687.522083 |       0.027 |        2.00 |      687.549355 |    8.65e-07 |        4.00 |

**What this shows:** Error falls as h gets smaller, much faster for Simpson's. "Order" ~2 and ~4 confirm the theory. Simpson's is blank for n = 3 because it needs an even number of intervals.

## Table 2 - Average volume (00:00-16:00)

Average = (1/T)·∫V(t)dt over 0-960 min, from sampled volumes. **Exact answer = 614.849519 L.**

| Step h (min) | Intervals n | Trapezoidal (L) | Trap. error | Simpson 1/3 (L) | Simp. error |
| ------------ | ----------: | --------------: | ----------: | --------------: | ----------: |
| 240          |           4 |      608.232429 |       6.617 |      615.394401 |       0.545 |
| 120          |           8 |      613.218253 |       1.631 |      614.880195 |       0.031 |
| 60           |          16 |      614.443106 |       0.406 |      614.851390 |       0.002 |
| 30           |          32 |      614.748003 |       0.102 |      614.849636 |    1.16e-04 |
| 15           |          64 |      614.824146 |       0.025 |      614.849527 |    7.25e-06 |
| 5            |         192 |      614.846700 |       0.003 |      614.849520 |    8.95e-08 |

**What this shows:** Same pattern as Table 1: Simpson's 1/3 is accurate even with few readings.

## Table 3 - When does the tank cross full / low? (tolerance 10⁻⁶ min)

IVT check first (sign change in an hourly scan), then both methods refine the time. *Rising* = tank filling past the level, *falling* = draining past it.

| Event          | Level (L) | Exact time | Exact (min) | Bisection (min) | Bis. iters | Bis. error | Newton-R (min) | NR iters | NR error |
| -------------- | --------: | ---------: | ----------: | --------------: | ---------: | ---------: | -------------: | -------: | -------: |
| full (rising)  |       800 |      09:13 |  552.749548 |      552.749547 |         26 |   8.50e-07 |     552.749548 |        4 | 4.55e-13 |
| full (falling) |       800 |      14:47 |  887.250452 |      887.250453 |         26 |   8.50e-07 |     887.250452 |        4 | 4.55e-13 |
| low (rising)   |       300 |      02:59 |  179.349224 |      179.349224 |         26 |   1.09e-07 |     179.349224 |        4 | 2.84e-13 |
| low (falling)  |       300 |      21:01 | 1260.650776 |     1260.650776 |         26 |   1.09e-07 |    1260.650776 |        4 | 4.55e-13 |

**What this shows:** Both methods find every crossing. Newton-Raphson needs about 6x fewer iterations and is even more accurate.

## Table 4 - Iterations needed vs tolerance

First "full" crossing (09:13), starting from a 60-min bracket.

| Tolerance | Bisection iters | Bisection error | Newton-R iters | Newton-R error |
| --------- | --------------: | --------------: | -------------: | -------------: |
| 1e-02     |              13 |           0.002 |              3 |       6.78e-09 |
| 1e-04     |              20 |        2.87e-05 |              4 |       4.55e-13 |
| 1e-06     |              26 |        8.50e-07 |              4 |       4.55e-13 |
| 1e-08     |              33 |        4.84e-09 |              4 |       4.55e-13 |
| 1e-10     |              40 |        1.52e-11 |              5 |       3.41e-13 |

**What this shows:** Bisection halves the bracket each step (linear convergence), so iterations grow steadily. Newton-Raphson converges quadratically: the number of correct digits roughly doubles each step.

*Generated by `python -m backend.error_tables --out docs/error_tables.md`*
