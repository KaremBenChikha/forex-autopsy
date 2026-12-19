# Pre-registration (written 2026-12-18 after DESIGN, before any VALIDATION run)

Selection uses DESIGN results only (results/design.csv, results/design-sel.csv, trials.csv).

Validation set (run once each): every variant that passed the rule on DESIGN under IBKR costs, every
robustness variant of the RSI2 rule, and the best DESIGN variant of each family that failed:
ON-SPY, ON-QQQ, TOM-3-3, FOMC-10, MAY, CAL-U, VTS<0.95, VIX<20, BH-USMV, LV-REG.

Holdout candidates, frozen now (holdout run exactly once each, only if they also pass VALIDATION, except H2
which runs once regardless because task question 3 asks whether the effect survived after 2022):
- H1 CMB-MR-CAL: SPY held if the RSI2 rule is long OR turn-of-month (last day, first 3) OR FOMC day-before/day-of.
- H2 MR-RSI10-rsi70-SPY: SPY, RSI(2) close < 10 and close > 200-day SMA, exit RSI(2) > 70, orders at next open.
- H3 CMB-MR-L15: H2 at 1.5x margin (not possible in a TFSA).
- H4 MR-RSI10-rsi70-QQQ: same rule on QQQ.
- H5 BH-SPLV: factor-family representative (largest DESIGN Sharpe margin over SPY among factor ETFs).
No parameter is changed after this point.

## Addendum (written after VALIDATION, before any HOLDOUT run)

Validation outcome: H1, H3, H4, H5 fail VALIDATION, so they get no holdout run. H2 fails VALIDATION and runs
holdout once anyway (informational, as declared above). Two variants that were not pre-registered passed both
DESIGN and VALIDATION: MR-IBS-QQQ (QQQ, IBS = (close - low) / (high - low) < 0.2 and close > 200-day SMA, exit
close > 5-day SMA, orders at next open) and BH-MTUM (buy and hold MTUM). They are added as holdout candidates
H6 and H7. **They were chosen after seeing validation, out of 18 DESIGN passes and about 40 validation runs:**
treat their validation numbers as selected, and rely on the holdout and the multiple-testing haircut.
IBS robustness variants (+-30 % on threshold, trend length, exit length, and on SPY) were run on DESIGN and
VALIDATION before the holdout; they are not holdout candidates. Holdout run list, final: H2, H6, H7.
