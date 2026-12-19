**NOTHING PASSES: buy the index.** None of 91 variants of documented equity-market effects tradeable at CAD 10,000 beats SPY buy-and-hold under the protocol. All three candidates that reached the holdout lost to SPY there (2022-2026), even before costs.

Session: equity-lab/stocks, 2026-12-18. Research only: no broker account, no order, no key. Code: `src/` (engine `lab.py`, variants
`ideas.py`, runner `run.py`, report `report.py`, `table.py`). Every evaluation is in `trials.csv`. Selection rules are in
`PREREGISTRATION.md`, written before validation, with an addendum written before the holdout.

## 1. Verdict and benchmark comparison

- **Recommendation:** put the CAD 10,000 in the index plan. No variant passed in both validation and holdout.
- **The rule:** Sharpe at least SPY + 0.2 with max drawdown at most 2/3 of SPY's, or CAGR at least SPY's with drawdown no worse.
- **The holdout:** 2022-01-03 to 2026-12-17, run once per candidate.
  - SPY made 9.8 % a year (Sharpe 0.40, max drawdown -24 %).
  - The three candidates made 5.9 % to 9.0 % net.
  - Before costs they made 6.7 % to 9.0 %.
  - They fail with or without costs, so the IBKR fee figures I could not verify (section 6) do not change the verdict.
- **Where these effects look good:** drawdown, not return.
  - The mean-reversion rules sit in the market 13 to 25 % of the time.
  - Their drawdowns are 8 to 15 % against SPY's 24 to 54 %.
  - They earn 4 to 7 % a year, about T-bills plus a little.
  - A 60/40 SPY/AGG portfolio gets the same drawdown reduction more cheaply and more reliably.
  - With 1.5x margin, which a TFSA does not allow, the best combination fell to a 0.51 Sharpe in validation against SPY's 0.93.
- **Nearest miss:** MR-IBS-QQQ (section 4). It is the only rule that passed design and validation, and it was not pre-registered.
  - **Holdout:** 6.5 % a year, Sharpe 0.28, drawdown -11 %, against SPY's 9.8 %, 0.40 and -24 %.
  - **Holdout trades:** gross edge fell to 24 bps a trade (t 1.6), from 83 bps in validation.
- **Second nearest:** VTS<0.95, SPY only while VIX/VIX3M is below 0.95.
  - **Sharpe margin over SPY:** 0.15 in design and 0.19 in validation (0.2 needed).
  - **Drawdown:** about a third of SPY's.
  - It failed design, so the protocol gave it no holdout run. Its holdout is still untouched.

## 2. Benchmarks (same engine, CAD 10,000 = USD 6,900, whole shares, costs as in section 6)

Cells are CAGR % / volatility % / Sharpe / max drawdown %. Sharpe is on daily returns over the 3-month T-bill.
- Design starts 1993-01-29.
- The 60/40 uses VBMFX before AGG existed (2003-09) and rebalances at 5 % drift.
- T-bills under ws_usd are negative because of the CAD 10 a month USD-account fee.
- Whole-share rounding moves results by about plus or minus 0.2 % a year, which is why ws_cad can show above ibkr.

| Benchmark | Regime | Design CAGR/vol/Sh/DD | Valid CAGR/vol/Sh/DD | Holdout CAGR/vol/Sh/DD |
|---|---|---|---|---|
| SPY | ibkr | 8.8 / 18.5 / 0.41 / -54 | 17.1 / 17.5 / 0.93 / -33 | 9.8 / 17.0 / 0.40 / -24 |
| SPY | ws_usd | 8.2 / 18.4 / 0.38 / -55 | 16.6 / 17.6 / 0.91 / -33 | 8.6 / 17.0 / 0.34 / -24 |
| SPY | ws_cad | 8.7 / 18.4 / 0.41 / -54 | 17.3 / 17.6 / 0.94 / -33 | 9.6 / 16.9 / 0.39 / -24 |
| 6040 | ibkr | 7.9 / 11.4 / 0.50 / -36 | 12.0 / 10.8 / 1.02 / -21 | 6.1 / 10.7 / 0.24 / -19 |
| 6040 | ws_usd | 7.3 / 11.3 / 0.45 / -36 | 10.9 / 10.6 / 0.93 / -21 | 5.1 / 10.8 / 0.14 / -19 |
| 6040 | ws_cad | 7.8 / 11.4 / 0.49 / -35 | 11.9 / 10.7 / 1.01 / -21 | 5.3 / 10.7 / 0.16 / -20 |
| TBILL | ibkr | 2.6 / 0.2 / -0.00 / 0 | 0.9 / 0.1 / 0.03 / 0 | 4.1 / 0.2 / 0.07 / 0 |
| TBILL | ws_usd | 1.7 / 0.3 / -3.31 / -5 | -0.2 / 0.3 / -3.54 / -2 | 2.9 / 0.3 / -3.32 / -0 |
| TBILL | ws_cad | 2.6 / 0.2 / -0.00 / 0 | 0.9 / 0.1 / 0.03 / 0 | 4.1 / 0.2 / 0.07 / 0 |
| QQQ | ibkr | 5.1 / 29.0 / 0.25 / -83 | 24.5 / 20.9 / 1.11 / -28 | 11.1 / 23.2 / 0.40 / -34 |


## 3. Every idea

**Economic story and source:**

1. **Overnight vs intraday** (Cliff, Cooper & Gulen 2008; Lou, Polk & Skouras 2019, JFE).
   - **Story:** a premium for holding through the closed market; institutions trade near the open and retail near the close.
   - **Gross result:** real and large. SPY earns 4.1 to 4.8 bps a night and QQQ 5.9 to 6.0. The intraday half earns about 0 in design.
   - **Why it fails:** two orders a day cost about 7 bps round trip at IBKR. That is USD 1 commission on USD 6,900 twice, plus 2 bps slippage on each order, plus half spreads.
     - That is 17 % a year of drag against at most 12 to 15 % gross.
     - At Wealthsimple: no commission, but CAD 10 a month for the USD account and slippage remain. I could not confirm that MOO or MOC orders exist there.
     - In design, 1990s spreads (1/8 and 1/16 of a dollar) wipe out the account.
   - **Verdict:** dead at retail size.
2. **Calendar effects.** All are traded at the close, with dates known in advance, so this is not an MOC approximation.
   - **Turn of month:** Ariel 1987; Lakonishok & Smidt 1988; McConnell & Xu 2008. Story: month-end pay and pension flows.
   - **Pre-holiday:** Ariel 1990.
   - **Pre-FOMC drift:** Lucca & Moench 2015, JF.
   - **FOMC-day announcement premium:** Savor & Wilson 2013.
   - **Options-expiry week:** Stivers & Sun 2013. Story: hedge rebalancing.
   - **Sell in May:** Bouman & Jacobsen 2002, AER.
   - **Result:** at best a Sharpe close to SPY's at a fraction of the return. Pre-FOMC drift faded: Sharpe 0.47 in design, 0.15 in validation, which matches later studies finding it faded after 2015. Pre-holiday is negative after costs.
   - **Combinations:** CAL-U (union of the calendar effects) has Sharpe 0.48 against SPY's 0.93 in validation.
3. **Short-term mean reversion on index ETFs.**
   - **Sources:** Jegadeesh 1990; Lehmann 1990; Nagel 2012, RFS ("Evaporating liquidity": reversal profits pay for liquidity provision). Practitioner rules: Connors & Alvarez 2008 (RSI2); Pagonidis 2014, NAAIM (IBS).
   - **The effect is real and shrinking.** Mean gross gain a trade for SPY RSI(2) < 10 above its 200-day average, exit RSI(2) > 70, open to open:
     - design: 84 bps (t 6.0, 166 trades);
     - validation 2016-2021: 56 bps (t 2.2);
     - holdout 2022-2026: 40 bps (t 1.5).
   - **IBS:**
     - QQQ: 34, then 83, then 24 bps.
     - SPY: 28, then 38, then 22 bps.
   - **Why it fails the rule:** the rules hold the index only 10 to 25 % of the time, so they earn T-bill-like returns plus a slice of equity return.
   - **Next-open execution:** costs about 0.1 Sharpe against the classic same-close fill (MR-RSI10-MOC rows, flagged as approximated).
   - **Answer to question 3:** it still "works" after 2016 and after 2022 in the sense of positive trades, but it never beats SPY.
4. **Volatility timing.**
   - **Sources:** Moreira & Muir 2017, JF (volatility-managed portfolios); Simon & Campasano 2014 (VIX futures basis). Story: backwardation marks stress and poor short-run risk-adjusted returns.
   - **VIX level filters:** fail.
   - **Term-structure filter VIX/VIX3M < 0.95:** cuts drawdown to a third but misses the Sharpe margin (section 1).
   - **Variance risk premium** (Carr & Wu 2009): not testable honestly at this size.
     - One cash-secured SPY put needs about USD 70,000 of collateral, and free option quote history does not exist.
     - Short-VIX ETPs changed design (XIV terminated in 2018, SVXY cut to -0.5x).
     - Reference only, not tradeable and not costed: the CBOE PutWrite index had Sharpe 0.52 against SPY's 0.41 in design, and 0.42 against 0.94 in validation.
5. **Factor ETFs since inception** (2011-2013).
   - **Sources:** low volatility, Baker, Bradley & Wurgler 2011 and Frazzini & Pedersen 2014; momentum, Jegadeesh & Titman 1993; quality, Asness, Frazzini & Pedersen 2019; factor rotation, Gupta & Kelly 2019.
   - **Design is only 2.5 to 4.7 years here,** so these design passes carry little weight.
   - **USMV, SPLV, QUAL:** lag SPY in validation.
   - **MTUM:** passed validation by 0.1 % of drawdown (-32.9 % against -33.0 %), then lagged in the holdout: 9.0 % against 9.8 %, drawdown -29 % against -24 %.
   - **Rotations between them:** fail.
6. **Post-earnings drift or momentum in single large caps: untestable with free data.**
   - A point-in-time S&P 500 membership list can be rebuilt from public change logs.
   - Free sources drop delisted tickers, so the removed members, the losers, have no prices.
   - Point-in-time earnings dates and consensus surprises (I/B/E/S-type data) are not free.
   - Any free-data result would be SURVIVORSHIP-BIASED, so none was run.
7. **Combinations of design survivors**, defined on design only.
   - CMB-MR-CAL: RSI2 rule OR turn of month OR FOMC.
   - CMB-MR-L15: RSI2 at 1.5x margin.
   - CMB-MR-SQ: SPY and QQQ sleeves.
   - All passed design and all failed validation.

**Columns:**
- Each period cell is CAGR % / vol % / Sharpe / max drawdown %, after IBKR costs.
- "In mkt" and "Orders/yr" are for the last period run.
- Cost drag is gross CAGR minus net CAGR per broker regime, for the last period run.
  - **IB:** IBKR Pro Fixed, USD 0.005 a share, USD 1 minimum.
  - **WS-USD:** Wealthsimple USD account, no commission, CAD 10 a month on Core.
  - **WS-CAD:** Wealthsimple CAD account, 1.5 % FX on every order.
- All regimes add half the spread and 2 bps slippage (3 bps for factor ETFs and AGG).
- Pass is P or F per period under IBKR costs; "-" means the protocol did not run that period.
- Rows -R- and -NT are robustness checks: plus or minus 30 % parameter changes, and no trend filter.

| ID | Family | Design CAGR/vol/Sh/DD | Valid CAGR/vol/Sh/DD | Holdout CAGR/vol/Sh/DD | In mkt % | Orders/yr | Cost drag %/yr IB / WS-USD / WS-CAD | SPY same window (last period run) CAGR/Sh/DD | Pass D/V/H |
|---|---|---|---|---|---|---|---|---|---|
| ON-SPY | overnight | -18.2 / 4.6 / -4.84 / -99 | -10.0 / 11.7 / -0.91 / -56 | - | 50 | 504 | 22.3 / 13.1 / 56.3 | 17.1 / 0.93 / -33 | F/F/- |
| ON-SPY-T | overnight | -17.3 / 4.4 / -4.86 / -99 | - | - | 9 | 91 | 27.6 / nan / 28.5 | 8.8 / 0.41 / -54 | F/-/- |
| ID-SPY | overnight | -18.3 / 6.0 / -3.75 / -99 | - | - | 7 | 75 | 19.3 / nan / 19.2 | 8.8 / 0.41 / -54 | F/-/- |
| ON-QQQ | overnight | -28.3 / 13.4 / -2.55 / -100 | -6.7 / 13.1 / -0.53 / -49 | - | 50 | 504 | 22.3 / 14.0 / 65.0 | 17.1 / 0.93 / -33 | F/F/- |
| ON-QQQ-T | overnight | -21.6 / 8.6 / -3.00 / -99 | - | - | 33 | 328 | 31.9 / 13.5 / 37.9 | 4.6 / 0.23 / -54 | F/-/- |
| ID-QQQ | overnight | -28.8 / 19.8 / -1.71 / -100 | - | - | 10 | 105 | 22.0 / nan / 21.9 | 4.6 / 0.23 / -54 | F/-/- |
| TOM-1-2 | calendar | 3.4 / 7.2 / 0.14 / -15 | - | - | 14 | 24 | 1.5 / 2.1 / 21.7 | 8.8 / 0.41 / -54 | F/-/- |
| TOM-1-3 | calendar | 4.1 / 8.1 / 0.22 / -18 | - | - | 19 | 24 | 1.5 / 2.0 / 22.4 | 8.8 / 0.41 / -54 | F/-/- |
| TOM-1-4 | calendar | 4.1 / 9.2 / 0.20 / -29 | - | - | 24 | 24 | 1.5 / 2.1 / 22.9 | 8.8 / 0.41 / -54 | F/-/- |
| TOM-2-2 | calendar | 3.9 / 8.4 / 0.19 / -16 | - | - | 19 | 24 | 1.5 / 2.1 / 22.3 | 8.8 / 0.41 / -54 | F/-/- |
| TOM-2-3 | calendar | 4.7 / 9.1 / 0.26 / -21 | - | - | 24 | 24 | 1.5 / 2.0 / 23.1 | 8.8 / 0.41 / -54 | F/-/- |
| TOM-2-4 | calendar | 4.7 / 10.1 / 0.24 / -34 | - | - | 29 | 24 | 1.5 / 2.0 / 23.5 | 8.8 / 0.41 / -54 | F/-/- |
| TOM-3-2 | calendar | 5.0 / 9.2 / 0.30 / -19 | - | - | 24 | 24 | 1.5 / 2.1 / 23.5 | 8.8 / 0.41 / -54 | F/-/- |
| TOM-3-3 | calendar | 5.8 / 9.9 / 0.36 / -19 | 4.1 / 8.7 / 0.40 / -11 | - | 29 | 24 | 0.9 / 1.7 / 30.8 | 17.1 / 0.93 / -33 | F/F/- |
| TOM-3-4 | calendar | 5.7 / 10.8 / 0.33 / -34 | - | - | 33 | 24 | 1.5 / 2.0 / 25.0 | 8.8 / 0.41 / -54 | F/-/- |
| PREHOL-1 | calendar | 1.7 / 3.0 / -0.28 / -5 | - | - | 3 | 18 | 1.1 / 1.9 / 18.8 | 8.8 / 0.41 / -54 | F/-/- |
| PREHOL-2 | calendar | 1.6 / 4.0 / -0.22 / -9 | - | - | 7 | 18 | 1.1 / 2.0 / 18.7 | 8.8 / 0.41 / -54 | F/-/- |
| FOMC-0 | calendar | 3.9 / 3.4 / 0.39 / -5 | - | - | 3 | 15 | 0.9 / 1.6 / 19.4 | 8.8 / 0.41 / -54 | F/-/- |
| FOMC-1 | calendar | 2.4 / 4.0 / -0.02 / -13 | - | - | 3 | 15 | 0.9 / 1.6 / 18.4 | 8.8 / 0.41 / -54 | F/-/- |
| FOMC-10 | calendar | 5.0 / 5.3 / 0.47 / -12 | 1.5 / 4.2 / 0.15 / -5 | - | 6 | 16 | 0.6 / 1.6 / 21.6 | 17.1 / 0.93 / -33 | F/F/- |
| OPEX-W | calendar | 3.7 / 9.3 / 0.15 / -29 | - | - | 23 | 24 | 1.5 / 2.1 / 22.5 | 8.8 / 0.41 / -54 | F/-/- |
| OPEX-A | calendar | 1.1 / 8.5 / -0.13 / -21 | - | - | 23 | 24 | 1.5 / 2.4 / 19.5 | 8.8 / 0.41 / -54 | F/-/- |
| MAY | calendar | 7.8 / 12.6 / 0.45 / -36 | 9.6 / 14.9 / 0.62 / -33 | - | 49 | 2 | 0.2 / 1.2 / 3.4 | 17.1 / 0.93 / -33 | F/F/- |
| CAL-U | calendar | 6.6 / 9.8 / 0.43 / -28 | 4.8 / 8.6 / 0.48 / -11 | - | 26 | 46 | 1.8 / 2.2 / 44.9 | 17.1 / 0.93 / -33 | F/F/- |
| MR-RSI5-sma5-SPY | meanrev | 4.7 / 5.2 / 0.41 / -16 | - | - | 5 | 7 | 0.4 / 1.1 / 10.6 | 8.8 / 0.41 / -54 | F/-/- |
| MR-RSI5-rsi70-SPY | meanrev | 5.2 / 5.6 / 0.47 / -16 | - | - | 6 | 7 | 0.4 / 1.1 / 10.4 | 8.8 / 0.41 / -54 | F/-/- |
| MR-RSI10-sma5-SPY | meanrev | 6.4 / 6.6 / 0.58 / -15 | - | - | 10 | 15 | 0.9 / 1.4 / 21.3 | 8.8 / 0.41 / -54 | F/-/- |
| MR-RSI10-rsi70-SPY | meanrev | 7.4 / 7.2 / 0.68 / -15 | 4.3 / 7.0 / 0.50 / -9 | 5.9 / 6.8 / 0.30 / -8 | 18 | 18 | 0.8 / 1.7 / 24.1 | 9.8 / 0.40 / -24 | P/F/F |
| MR-RSI20-sma5-SPY | meanrev | 5.9 / 8.2 / 0.42 / -15 | - | - | 19 | 28 | 1.7 / 2.1 / 24.3 | 8.8 / 0.41 / -54 | F/-/- |
| MR-RSI20-rsi70-SPY | meanrev | 7.1 / 8.9 / 0.53 / -14 | - | - | 23 | 25 | 1.5 / 2.0 / 25.2 | 8.8 / 0.41 / -54 | F/-/- |
| MR-DN3-SPY | meanrev | 3.3 / 4.3 / 0.18 / -8 | - | - | 5 | 17 | 1.1 / 1.8 / 20.1 | 8.8 / 0.41 / -54 | F/-/- |
| MR-DN4-SPY | meanrev | 3.3 / 3.1 / 0.22 / -8 | - | - | 2 | 6 | 0.4 / 1.1 / 9.5 | 8.8 / 0.41 / -54 | F/-/- |
| MR-IBS-SPY | meanrev | 5.7 / 8.4 / 0.40 / -15 | 7.2 / 8.5 / 0.75 / -12 | - | 24 | 49 | 1.9 / 2.5 / 46.8 | 17.1 / 0.93 / -33 | F/F/- |
| MR-RSI10-NT-SPY | meanrev | 8.0 / 10.8 / 0.53 / -24 | - | - | 17 | 24 | 1.5 / 1.9 / 26.4 | 8.8 / 0.41 / -54 | F/-/- |
| MR-RSI10-MOC-SPY | meanrev | 6.7 / 6.3 / 0.65 / -15 | 3.8 / 6.6 / 0.45 / -9 | - | 11 | 16 | 0.7 / 1.6 / 21.8 | 17.1 / 0.93 / -33 | P/F/- |
| MR-RSI10-NC-SPY | meanrev | 5.6 / 6.4 / 0.48 / -15 | - | - | 10 | 15 | 0.9 / 1.5 / 20.9 | 8.8 / 0.41 / -54 | F/-/- |
| MR-RSI5-sma5-QQQ | meanrev | 3.7 / 6.7 / 0.29 / -12 | - | - | 5 | 7 | 0.4 / 1.2 / 11.2 | 4.6 / 0.23 / -54 | F/-/- |
| MR-RSI5-rsi70-QQQ | meanrev | 5.4 / 7.3 / 0.50 / -13 | 3.4 / 7.6 / 0.36 / -9 | - | 8 | 9 | 0.4 / 1.4 / 13.2 | 17.1 / 0.93 / -33 | P/F/- |
| MR-RSI10-sma5-QQQ | meanrev | 5.3 / 8.7 / 0.43 / -15 | 1.4 / 8.2 / 0.10 / -9 | - | 12 | 16 | 0.6 / 1.7 / 21.4 | 17.1 / 0.93 / -33 | P/F/- |
| MR-RSI10-rsi70-QQQ | meanrev | 7.6 / 9.4 / 0.63 / -15 | 2.4 / 9.4 / 0.20 / -11 | - | 15 | 15 | 0.6 / 1.7 / 21.3 | 17.1 / 0.93 / -33 | P/F/- |
| MR-RSI20-sma5-QQQ | meanrev | 5.5 / 11.2 / 0.37 / -19 | 8.4 / 10.4 / 0.74 / -10 | - | 21 | 29 | 1.2 / 2.1 / 37.9 | 17.1 / 0.93 / -33 | P/F/- |
| MR-RSI20-rsi70-QQQ | meanrev | 7.6 / 12.0 / 0.52 / -19 | 10.0 / 11.3 / 0.82 / -11 | - | 24 | 28 | 1.2 / 2.1 / 37.4 | 17.1 / 0.93 / -33 | P/F/- |
| MR-DN3-QQQ | meanrev | 3.3 / 6.7 / 0.25 / -13 | - | - | 5 | 15 | 0.7 / 1.5 / 20.5 | 4.6 / 0.23 / -54 | F/-/- |
| MR-DN4-QQQ | meanrev | 2.9 / 4.2 / 0.26 / -7 | - | - | 2 | 6 | 0.3 / 1.2 / 9.2 | 4.6 / 0.23 / -54 | F/-/- |
| MR-IBS-QQQ | meanrev | 6.3 / 13.0 / 0.39 / -19 | 19.5 / 11.0 / 1.58 / -9 | 6.5 / 10.2 / 0.28 / -11 | 24 | 44 | 1.5 / 2.1 / 45.3 | 9.8 / 0.40 / -24 | P/P/F |
| MR-RSI10-NT-QQQ | meanrev | 11.7 / 16.8 / 0.63 / -30 | 1.3 / 12.7 / 0.09 / -19 | - | 15 | 19 | 0.7 / 1.6 / 24.7 | 17.1 / 0.93 / -33 | P/F/- |
| MR-RSI10-MOC-QQQ | meanrev | 5.4 / 9.0 / 0.42 / -15 | 2.5 / 8.2 / 0.23 / -9 | - | 12 | 16 | 0.7 / 1.7 / 21.5 | 17.1 / 0.93 / -33 | P/F/- |
| MR-RSI10-NC-QQQ | meanrev | 5.3 / 8.5 / 0.43 / -17 | 0.4 / 8.4 / -0.02 / -11 | - | 12 | 16 | 0.6 / 1.7 / 21.1 | 17.1 / 0.93 / -33 | P/F/- |
| MR-R-p7-SPY | meanrev-robust | 7.0 / 6.3 / 0.70 / -16 | 3.3 / 6.6 / 0.38 / -8 | - | 11 | 12 | 0.5 / 1.5 / 16.7 | 17.1 / 0.93 / -33 | P/F/- |
| MR-R-p13-SPY | meanrev-robust | 7.4 / 7.8 / 0.62 / -15 | 5.8 / 7.3 / 0.69 / -8 | - | 16 | 20 | 0.8 / 1.7 / 27.2 | 17.1 / 0.93 / -33 | P/F/- |
| MR-R-x49-SPY | meanrev-robust | 5.0 / 5.9 / 0.41 / -15 | 2.9 / 6.0 / 0.34 / -8 | - | 8 | 16 | 0.6 / 1.6 / 22.0 | 17.1 / 0.93 / -33 | F/F/- |
| MR-R-x91-SPY | meanrev-robust | 8.1 / 10.4 / 0.56 / -18 | 5.5 / 14.3 / 0.38 / -31 | - | 33 | 14 | 0.7 / 1.5 / 19.8 | 17.1 / 0.93 / -33 | F/F/- |
| MR-R-s140-SPY | meanrev-robust | 6.2 / 6.2 / 0.58 / -11 | 4.0 / 7.0 / 0.46 / -9 | - | 13 | 15 | 0.7 / 1.6 / 20.5 | 17.1 / 0.93 / -33 | F/F/- |
| MR-R-s260-SPY | meanrev-robust | 6.7 / 7.8 / 0.54 / -15 | 4.1 / 7.2 / 0.47 / -10 | - | 14 | 15 | 0.6 / 1.6 / 21.4 | 17.1 / 0.93 / -33 | F/F/- |
| MR-R-p7-QQQ | meanrev-robust | 6.7 / 8.2 / 0.60 / -13 | 1.6 / 8.9 / 0.12 / -11 | - | 12 | 13 | 0.5 / 1.6 / 17.8 | 17.1 / 0.93 / -33 | P/F/- |
| MR-R-p13-QQQ | meanrev-robust | 7.6 / 10.0 / 0.60 / -15 | 7.0 / 10.2 / 0.62 / -11 | - | 19 | 21 | 0.9 / 1.8 / 28.8 | 17.1 / 0.93 / -33 | P/F/- |
| MR-R-x49-QQQ | meanrev-robust | 3.6 / 8.1 / 0.25 / -18 | 1.0 / 7.4 / 0.04 / -12 | - | 10 | 16 | 0.6 / 1.6 / 21.5 | 17.1 / 0.93 / -33 | F/F/- |
| MR-R-x91-QQQ | meanrev-robust | 4.2 / 15.4 / 0.22 / -43 | 5.5 / 16.8 / 0.34 / -24 | - | 35 | 12 | 0.5 / 1.5 / 17.7 | 17.1 / 0.93 / -33 | F/F/- |
| MR-R-s140-QQQ | meanrev-robust | 7.4 / 9.2 / 0.62 / -15 | 1.9 / 9.4 / 0.15 / -11 | - | 15 | 15 | 0.6 / 1.6 / 20.8 | 17.1 / 0.93 / -33 | P/F/- |
| MR-R-s260-QQQ | meanrev-robust | 7.9 / 9.9 / 0.63 / -15 | 2.9 / 9.5 / 0.25 / -11 | - | 15 | 16 | 0.7 / 1.7 / 21.9 | 17.1 / 0.93 / -33 | P/F/- |
| IBS-R-p0.14-QQQ | ibs-robust | 4.6 / 12.3 / 0.27 / -19 | 16.6 / 9.8 / 1.53 / -9 | - | 19 | 37 | 1.7 / 2.4 / 49.0 | 17.1 / 0.93 / -33 | F/P/- |
| IBS-R-p0.26-QQQ | ibs-robust | 5.8 / 13.5 / 0.35 / -19 | 15.5 / 15.2 / 0.96 / -20 | - | 31 | 60 | 2.5 / 2.9 / 59.2 | 17.1 / 0.93 / -33 | P/F/- |
| IBS-R-s140-QQQ | ibs-robust | 4.8 / 12.4 / 0.29 / -22 | 18.9 / 10.4 / 1.62 / -9 | - | 23 | 48 | 2.1 / 2.7 / 59.2 | 17.1 / 0.93 / -33 | P/P/- |
| IBS-R-s260-QQQ | ibs-robust | 5.9 / 12.0 / 0.38 / -19 | 20.1 / 11.0 / 1.63 / -9 | - | 24 | 49 | 2.2 / 2.7 / 60.6 | 17.1 / 0.93 / -33 | P/P/- |
| IBS-R-e4-QQQ | ibs-robust | 4.7 / 12.5 / 0.28 / -21 | 18.0 / 10.8 / 1.50 / -9 | - | 22 | 50 | 2.2 / 2.7 / 59.3 | 17.1 / 0.93 / -33 | P/P/- |
| IBS-R-e6-QQQ | ibs-robust | 7.1 / 13.4 / 0.44 / -19 | 16.8 / 11.5 / 1.33 / -11 | - | 25 | 48 | 2.1 / 2.6 / 57.3 | 17.1 / 0.93 / -33 | P/P/- |
| IBS-R-NT-QQQ | ibs-robust | 11.3 / 22.1 / 0.51 / -40 | 22.9 / 15.5 / 1.35 / -18 | - | 29 | 56 | 2.6 / 2.9 / 65.6 | 17.1 / 0.93 / -33 | P/P/- |
| IBS-R-p0.14-SPY | ibs-robust | 6.1 / 7.8 / 0.46 / -15 | 6.2 / 8.1 / 0.67 / -11 | - | 19 | 39 | 1.7 / 2.3 / 44.6 | 17.1 / 0.93 / -33 | F/F/- |
| IBS-R-p0.26-SPY | ibs-robust | 4.8 / 8.9 / 0.28 / -15 | 6.2 / 9.4 / 0.59 / -14 | - | 31 | 61 | 2.5 / 2.9 / 49.3 | 17.1 / 0.93 / -33 | F/F/- |
| IBS-R-s140-SPY | ibs-robust | 5.5 / 7.9 / 0.39 / -13 | 6.5 / 8.5 / 0.67 / -12 | - | 24 | 48 | 2.0 / 2.5 / 46.1 | 17.1 / 0.93 / -33 | F/F/- |
| IBS-R-s260-SPY | ibs-robust | 6.1 / 8.9 / 0.41 / -15 | 7.1 / 8.6 / 0.73 / -12 | - | 25 | 50 | 2.0 / 2.5 / 46.9 | 17.1 / 0.93 / -33 | F/F/- |
| IBS-R-e4-SPY | ibs-robust | 5.2 / 8.1 / 0.35 / -15 | 6.7 / 8.1 / 0.72 / -12 | - | 23 | 49 | 1.9 / 2.5 / 46.7 | 17.1 / 0.93 / -33 | F/F/- |
| IBS-R-e6-SPY | ibs-robust | 6.0 / 8.6 / 0.42 / -14 | 7.4 / 8.7 / 0.76 / -12 | - | 25 | 49 | 2.0 / 2.5 / 47.2 | 17.1 / 0.93 / -33 | F/F/- |
| IBS-R-NT-SPY | ibs-robust | 8.9 / 13.9 / 0.50 / -34 | 9.6 / 13.4 / 0.69 / -24 | - | 29 | 56 | 2.2 / 2.7 / 51.2 | 17.1 / 0.93 / -33 | P/F/- |
| CMB-MR-L15 | combo | 9.9 / 10.8 / 0.69 / -22 | 6.0 / 10.7 / 0.51 / -15 | - | 13 | 15 | 0.9 / 1.9 / 30.8 | 17.1 / 0.93 / -33 | P/F/- |
| CMB-MR-SQ | combo | 6.5 / 7.2 / 0.66 / -15 | 3.1 / 7.5 / 0.31 / -8 | - | 18 | 30 | 0.9 / 1.7 / 20.5 | 17.1 / 0.93 / -33 | P/F/- |
| CMB-MR-CAL | combo | 10.8 / 11.3 / 0.74 / -26 | 7.7 / 10.1 / 0.69 / -13 | - | 33 | 42 | 1.7 / 2.2 / 46.4 | 17.1 / 0.93 / -33 | P/F/- |
| VIX<20 | vix | 4.1 / 8.7 / 0.21 / -24 | 6.6 / 8.9 / 0.65 / -15 | - | 72 | 16 | 0.7 / 1.5 / 22.4 | 17.1 / 0.93 / -33 | F/F/- |
| VIX<25 | vix | 4.3 / 12.2 / 0.19 / -49 | - | - | 80 | 10 | 0.4 / 1.1 / 14.0 | 8.8 / 0.41 / -54 | F/-/- |
| VIX<30 | vix | 5.8 / 14.2 / 0.29 / -54 | - | - | 90 | 5 | 0.2 / 0.9 / 7.8 | 8.8 / 0.41 / -54 | F/-/- |
| VTS<0.95 | vix | 6.6 / 10.9 / 0.56 / -25 | 13.0 / 10.5 / 1.13 / -10 | - | 81 | 21 | 1.0 / 1.8 / 30.8 | 17.1 / 0.93 / -33 | F/F/- |
| VTS<1.0 | vix | 7.1 / 14.0 / 0.50 / -35 | - | - | 85 | 19 | 0.8 / 1.6 / 26.1 | 7.4 / 0.41 / -55 | F/-/- |
| VTS<1.05 | vix | 6.5 / 16.5 / 0.41 / -52 | - | - | 94 | 7 | 0.3 / 1.3 / 11.1 | 7.4 / 0.41 / -55 | F/-/- |
| BH-USMV | factor | 14.6 / 10.5 / 1.35 / -9 | 13.7 / 15.1 / 0.86 / -32 | - | 100 | 0 | 0.1 / 1.1 / 0.1 | 17.1 / 0.93 / -33 | F/F/- |
| BH-SPLV | factor | 12.7 / 12.4 / 1.02 / -12 | 12.3 / 16.3 / 0.74 / -35 | - | 100 | 0 | 0.2 / 0.8 / 0.2 | 17.1 / 0.93 / -33 | P/F/- |
| BH-QUAL | factor | 12.3 / 12.9 / 0.96 / -11 | 16.5 / 17.7 / 0.90 / -34 | - | 100 | 0 | -0.0 / 1.1 / -0.1 | 17.1 / 0.93 / -33 | P/F/- |
| BH-MTUM | factor | 15.7 / 14.1 / 1.10 / -11 | 18.1 / 20.3 / 0.87 / -33 | 9.0 / 22.7 / 0.32 / -29 | 100 | 0 | 0.0 / 1.0 / -0.1 | 9.8 / 0.40 / -24 | P/P/F |
| ROT-3 | factor | 8.5 / 13.5 / 0.67 / -11 | - | - | 100 | 10 | 1.4 / 2.4 / 15.5 | 9.1 / 0.74 / -11 | F/-/- |
| ROT-6 | factor | 10.5 / 14.1 / 0.77 / -11 | - | - | 100 | 6 | 1.0 / 2.0 / 9.2 | 10.6 / 0.84 / -11 | F/-/- |
| ROT-12 | factor | 10.9 / 14.9 / 0.76 / -11 | 17.7 / 19.4 / 0.89 / -34 | - | 100 | 3 | 0.4 / 1.2 / 5.6 | 17.1 / 0.93 / -33 | P/F/- |
| LV-REG | factor | 13.4 / 13.4 / 1.01 / -13 | 15.5 / 16.9 / 0.88 / -36 | - | 100 | 8 | 0.7 / 1.4 / 13.3 | 17.1 / 0.93 / -33 | F/F/- |


## 4. Nearest miss, specified exactly: MR-IBS-QQQ (does NOT pass, do not trade it)

- **Ticker:** QQQ, or QQQM, about USD 250, for finer sizing.
- **Signal at the 16:00 close:** IBS = (close - low) / (high - low) < 0.2, and the adjusted close is above its 200-day simple moving average.
- **Entry:** market-on-open buy at the next session open, all equity in whole shares.
- **Exit:** after a close above the 5-day simple moving average, market-on-open sell at the next open.
- **No stop, no leverage.**
- **Activity:** about 21 to 24 round trips a year (44 orders), average hold 2.5 to 2.9 days, in the market about 24 % of the time.
- **Why it is only a miss:**
  - It was picked after seeing validation (PREREGISTRATION addendum).
  - It works on QQQ but not on SPY (all 8 SPY variants fail validation).
  - Validation 2016-2021 was a tech bull market in which QQQ itself made 24.5 % a year, more than the rule's 19.5 %.
  - Holdout gross edge fell to 24 bps a trade.
  - **Deflated Sharpe** of its daily active return against SPY (Bailey & Lopez de Prado):
    - design: 0.00 (N = 91 variants);
    - validation: 0.01 (N = 55 runs);
    - holdout: active return t = -0.55.

## 5. Trial count and multiple-testing haircut

- **Count:** 150 evaluations of 91 variants: 92 design, 55 validation, 3 holdout.
- **Design:**
  - 31 design runs passed the rule after IBKR costs (59 before costs). Most are mean-reversion and factor variants, scored against SPY over short or bear-heavy windows (QQQ from 1999, factor ETFs from 2011).
  - Best design information ratio against SPY: ROT-12, 0.90 a year, deflated Sharpe 0.40 against a 0.95 bar.
- **Validation:** 8 passed, all QQQ-IBS variants. Best validation information ratio: IBS-R-NT-QQQ, 0.35, deflated Sharpe 0.04.
- **Holdout:** 0 of 3 passed.
- **Conclusion:** nothing is significant after the haircut, in any period.

## 6. Costs, fees and what was verified

- **Wealthsimple**, verified 2026-12-18 on wealthsimple.com/en-ca/pricing and /legal/fees/trade:
  - US stock commission is USD 0. Exchange, ECN and TAF fees may be passed on.
  - Trading US stocks from a CAD account costs 1.5 % FX on every order. That makes every active rule here lose 20 to 65 % a year (WS-CAD column).
  - A USD account costs CAD 10 a month on Core (free on Premium, CAD 100k+). That is 1.2 % a year on CAD 10,000.
  - CAD-to-USD account conversion costs 1.5 % under CAD 10,000 and 1.0 % from CAD 10,000.
  - Not verified: order types (MOO/MOC), and interest on cash in the trading account.
- **Interactive Brokers Canada: NOT verified.** Its pages refused the fetch (HTTP 403). I used the task's figures:
  - USD 0.005 a share, USD 1 minimum, capped at 1 % of trade value;
  - about USD 2 to convert CAD to USD;
  - cash at T-bill minus 0.5 %;
  - margin at T-bill plus 1.5 %.
  - Before relying on any IBKR number, check commissions-stocks.php and the interest-rate page by hand. In particular, check whether IBKR pays anything on the first USD 10,000 of cash or on accounts under USD 100,000.
  - If it pays nothing, the timing rules lose a further 2 to 4 % a year in the holdout, and the verdict only gets stronger.
- **Cash:** earns T-bill minus 0.5 % on the end-of-day balance, as the protocol says.
- **Price data:** yfinance daily OHLC, split-adjusted, with dividends credited on the ex-date. Execution prices are the official open or close plus half spread and slippage.
- **Pre-decimal spreads:** taken as 1/8 dollar (to 1997-06) and 1/16 (to 2001-04), which penalises design-period trading. Check: validation and holdout, with modern spreads, fail too.

## 7. Expected dollar outcome on CAD 10,000 (historical rolling windows, USD returns, currency ignored)

| Plan | 1-year gain, 5th / 50th / 95th percentile | 5-year gain, 5th / 50th / 95th percentile |
|---|---|---|
| SPY buy and hold, 1993-2026 | -1,900 / +1,400 / +3,500 | -1,000 / +7,100 / +18,600 |
| Nearest miss IBS-QQQ, IBKR costs, 2000-2026 | -500 / +600 / +3,300 | +700 / +3,100 / +17,300 |
| RSI2-SPY, IBKR costs, 1994-2026 | -200 / +600 / +1,800 | +1,300 / +3,000 / +12,400 |

- **Read:** the timing rules trade upside for a smaller worst case. Their median 5-year gain is less than half the index's.
- **Realistic range for the index** over 5 years: about -1,000 to +18,600 CAD, median about +7,000, before currency moves.
- **Currency:** USD/CAD alone can move the CAD value by plus or minus 10 % over 5 years.

## 8. Tax and account notes (not tax advice; check with a Canadian accountant)

- **Taxable account:**
  - Rules trading 15 to 50 times a year risk being treated as business income: fully taxable, not 50 % inclusion.
  - The superficial-loss rule (rebuying the same ETF within 30 days) defers most losses of a mean-reversion rule, because it re-enters SPY or QQQ within days.
  - US dividends: 15 % withholding, recoverable as a foreign tax credit.
- **TFSA:**
  - No margin, so the 1.5x variants are impossible.
  - The 15 % US dividend withholding is lost, about 0.1 to 0.2 % a year on SPY.
  - Frequent trading inside a TFSA can lead CRA to tax the TFSA as carrying on a business, the "day-trading in a TFSA" risk. A rule with 44 orders a year is in the grey zone.
- **RRSP:** exempt from US withholding on US-listed ETFs, but contribution room is the constraint.
- **For the index plan:** a CAD-listed S&P 500 ETF, or USD-listed SPY or VOO held in an RRSP, avoids FX friction entirely.
- **Whole shares:** SPY is about USD 719, so USD 6,900 buys 9 shares and leaves about 6 % idle. The simulation includes this. A real index plan would use a lower-priced or CAD-listed fund.

## 9. If the orchestrator still wants a 3-month paper run

It cannot prove anything: 3 months gives about 5 IBS-QQQ trades, and the effect needs years of trades to show up. If it runs anyway (paper only), check these:

1. **Open fills:** paper MOO fills against the official open. Measured slippage should be at most 2 bps on QQQ.
2. **Commissions:** the real commission on 25 to 30 shares (expected USD 1), and any pass-through exchange fees.
3. **Signal timing:** the signal can be computed from the 16:00 bar and an MOO order queued before 09:28 the next day.
4. **Trade count and edge:** about 2 trades a month, with mean gross edge per trade of at least 25 bps. Holdout was 24 bps; below that, the rule does not cover costs plus the forgone index return.
5. **VTS<0.95 alongside, as a pure observation.**
   - Its holdout is untouched, so it can be evaluated once, honestly, by the red team.
   - It would only matter if it beats SPY by more than 0.2 Sharpe with a third of SPY's drawdown.

## 10. Open risks and limits

- **IBKR fees and cash-interest rules:** not verified here (section 6). The verdict holds even at zero cost.
- **Old open prices:** yfinance opens for 1993-2000 are not audited.
- **Holdout picks:** two of the three holdout candidates (IBS-QQQ, MTUM) were picked after validation. This is disclosed, and they failed anyway.
- **Factor ETFs:** too short a design history to judge on design alone.
- **Out of scope:** single-stock effects (PEAD, momentum) need paid point-in-time data.
- **Overlap:** trend, momentum rotation and risk parity across asset classes belong to the sibling `equity-lab/etf/` session and are not covered here.
