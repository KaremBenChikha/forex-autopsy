| # | Idea (DESIGN unless noted) | DESIGN %/yr | VALID %/yr | HOLDOUT %/yr | Vol | Sharpe | Max DD | Trades/yr | Net financing/yr (of which markup) | t monthly | BE cost | Verdict (failed rules) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Trend MA 50/200, 9 majors | -1.2 | not run | not run | 7.4% | -0.12 | -37.1% | 51 | -1.04% (1.17%) | -0.56 | 0.18x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend MA 20/100, 9 majors | -2.3 | not run | not run | 8.1% | -0.24 | -43.4% | 58 | -1.10% (1.26%) | -0.96 | -0.29x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend TSMOM 3/6/12m, 9 majors | -3.2 | not run | not run | 8.4% | -0.33 | -50.1% | 131 | -0.98% (1.17%) | -1.38 | -0.27x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend TSMOM 12m, 9 majors | -4.2 | not run | not run | 7.9% | -0.49 | -52.3% | 105 | -0.91% (1.06%) | -1.89 | -1.02x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend breakout 100/50, 9 majors | -0.2 | not run | not run | 8.4% | 0.02 | -35.8% | 42 | -1.20% (1.37%) | 0.07 | 0.89x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend breakout 100/50, 9 majors, 10-sigma stop | +0.2 | +0.0 | not run | 10.3% | 0.07 | -36.5% | 22 | -1.70% (1.93%) | 0.27 | 1.08x | FAIL (R1, R2, R4, R5, R6, R7) |
| 1 | Trend breakout 55/20, 9 majors | -6.1 | not run | not run | 9.5% | -0.59 | -66.3% | 50 | -0.69% (0.85%) | -2.25 | -2.43x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend MA 50/200, 28 pairs | -3.3 | not run | not run | 7.0% | -0.43 | -55.3% | 164 | -1.17% (1.51%) | -1.83 | -0.45x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend MA 20/100, 28 pairs | -4.0 | not run | not run | 7.6% | -0.48 | -50.8% | 186 | -1.15% (1.48%) | -2.37 | -0.71x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend TSMOM 3/6/12m, 28 pairs | -3.9 | not run | not run | 8.2% | -0.43 | -49.8% | 421 | -1.09% (1.52%) | -1.95 | -0.20x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend TSMOM 12m, 28 pairs | -3.6 | not run | not run | 7.2% | -0.47 | -46.4% | 322 | -1.16% (1.46%) | -2.04 | -0.37x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend breakout 100/50, 28 pairs | -3.6 | not run | not run | 8.2% | -0.40 | -53.0% | 131 | -1.07% (1.39%) | -1.97 | -0.69x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 1 | Trend breakout 55/20, 28 pairs | -4.5 | not run | not run | 10.1% | -0.39 | -53.4% | 157 | -0.98% (1.36%) | -1.70 | -0.86x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 2 | Carry XS top3/bottom3 vs USD | -1.0 | not run | not run | 9.4% | -0.06 | -35.0% | 6 | +1.10% (2.51%) | -0.31 | 0.64x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 2 | Carry XS top2/bottom2 vs USD | -2.5 | not run | not run | 9.7% | -0.21 | -49.2% | 7 | +1.48% (1.83%) | -0.99 | -0.09x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 2 | Carry XS 3/3 + SPX<200d off | -1.5 | not run | not run | 7.7% | -0.15 | -42.4% | 30 | +0.79% (1.99%) | -0.73 | 0.43x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 2 | Carry XS 3/3 + AUDJPY<100d off | -0.1 | not run | not run | 6.2% | 0.01 | -24.6% | 44 | +0.55% (1.38%) | 0.03 | 0.93x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 2 | Carry XS 3/3 + AUDJPY off, 10-sigma stop | +1.1 | -3.9 | not run | 5.9% | 0.21 | -18.2% | 41 | +0.63% (1.70%) | 0.88 | 1.52x | FAIL (R1, R2, R3, R4, R5, R7) |
| 2 | Pair carry net of markup, top 3 crosses | +0.6 | not run | not run | 9.0% | 0.11 | -32.8% | 4 | +3.11% (1.17%) | 0.45 | 1.53x | FAIL (R1, R2, R4, R5, R7) |
| 2 | Pair carry net of markup, top 5 crosses | +1.1 | +1.9 | not run | 8.9% | 0.17 | -26.0% | 7 | +3.34% (1.40%) | 0.68 | 1.83x | FAIL (R1, R2, R4, R5, R7) |
| 2 | Pair carry top 3 + AUDJPY off | -0.3 | not run | not run | 5.9% | -0.02 | -31.2% | 21 | +1.69% (0.58%) | -0.08 | 0.66x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 2 | Pair carry top 5 + AUDJPY off | +0.4 | not run | not run | 5.9% | 0.10 | -22.7% | 34 | +1.80% (0.69%) | 0.40 | 1.43x | FAIL (R1, R2, R4, R5, R6, R7) |
| 3 | XS momentum 12-1m | -4.7 | not run | not run | 9.3% | -0.46 | -58.7% | 25 | -1.54% (1.74%) | -1.99 | -0.76x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 3 | XS momentum 3m | -6.1 | not run | not run | 9.6% | -0.58 | -64.3% | 36 | -1.30% (1.66%) | -2.52 | -1.08x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 3 | XS value (5y reversal) | -1.8 | not run | not run | 8.4% | -0.16 | -42.8% | 15 | -2.16% (2.01%) | -0.67 | 0.27x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 4 | Combo pair carry 5 + breakout 100/50 | +2.6 | +2.5 | +0.2 | 10.0% | 0.30 | -31.6% | 26 | +1.08% (3.06%) | 1.27 | 1.93x | FAIL (R1, R2, R4 over all 22 yrs, R5, R7) |
| 5 | Mean rev 3d z>2 hold 5, 9 majors | -2.1 | not run | not run | 5.1% | -0.39 | -39.5% | 80 | -0.22% (0.34%) | -1.70 | -1.15x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 5 | Mean rev 3d z>2 hold 5, 28 pairs | -5.8 | not run | not run | 11.5% | -0.45 | -66.0% | 249 | -0.50% (0.75%) | -2.38 | -0.92x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
| 5 | Mean rev 1d z>2.5 hold 3, 28 pairs | -3.5 | not run | not run | 8.6% | -0.36 | -49.2% | 134 | -0.13% (0.31%) | -1.91 | -1.21x | FAIL (R1, R2, R3, R4, R5, R6, R7) |
