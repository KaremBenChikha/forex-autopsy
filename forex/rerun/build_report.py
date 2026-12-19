"""Assemble ../RERUN.md from the prose below and the generated outputs in out/.   python build_report.py"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
rd = lambda f: open(os.path.join(HERE, "out", f)).read().strip()

HEAD = """# Rerun under our live configuration: go / no-go

Claude's clock strategy from the AI trading contest (audit: `REPORT.md`), rerun on the same HistData 1-minute data
with the configuration we intend to trade at OANDA Canada (Standard account). Done, 2026-12-18. Research
only: no broker account, no keys, no orders. Rules were fixed before the run and applied as written.

## Verdict: NO-GO on both legs and on the portfolio

- **Base case fails all 12 rules.** With fills one minute late and retail costs, each leg nets about **+0.5 pip a
  trade** out of sample 2021 to Nov 2026 (needed: 0.8), with a 90% confidence interval that includes zero, and the
  edge is **negative excluding 2022 and from 2023 onward** for both legs. At 0.3 lot per leg the portfolio makes
  **+3.3% a year with a 31.9% drawdown** (of $10,000), and a bootstrap year loses money **about 35% of the time** (35% weekly blocks, 37% monthly).
- **2022 carries everything.** Portfolio by year at 0.1 lot: 2021 +2.1%, 2022 +9.8%, 2023 -2.0%, 2024 -2.7%,
  2025 0.0%, 2026 -0.8%. The euro leg has lost money since 2023 even before the one-minute delay matters.
- **The yen leg is a timing question, not a cost question.** Filled at the exact clock minute (delay 0) the yen short
  would pass all four leg rules (+2.50 pips, CI [+1.28, +3.71], positive in every sub-period, break-even 3.9 pips).
  One minute late it nets +0.50 and fails. Tick data (19 fix days) shows a short gives up about 0.4 pip by entering 5 s late, 1 pip at 15 s and 2 pips at
  30 s, so
  whether a retail bot at OANDA gets a fill at 9:55:00 Tokyo, and at what spread, decides this leg. Only a demo
  account with logged fills can answer that; the backtest cannot.
- **The euro leg is NO-GO on any fill assumption.** Even at delay 0 it is +1.03 pips overall but +0.22 excluding 2022
  and -0.30 from 2023 onward, and its break-even cost (1.6 to 1.7 pips) is barely above OANDA's typical 1.0 pip spread
  plus slippage.
"""

CONFIG = """## Configuration ("ours", base case)

| Item | Setting |
|---|---|
| Legs | euro_short (EURUSD short 9:00 to 13:00 London, every weekday) and yen_short (USDJPY short 9:55 to 10:30 Tokyo, settlement days). yen_buy off. |
| Stops | author's: 0.5% (yen), 1.0% (euro) from the last closed 5-minute bar |
| Safety switch | author's rule (trade only while the sum of the last 140 / 500 paper results is above zero), paper results charged at OUR all-in cost; also reported with the switch off |
| Account | $10,000 USD, fixed lots, no compounding: 0.1, 0.2, 0.3 standard lot per leg (about 1x, 2x, 3x notional; the legs never overlap in time) |
| Costs, all-in round trip | EURUSD 1.0 pip + 0.2 slippage = 1.2; USDJPY 1.5 + 0.2 = 1.7; stop exits +0.5 pip |
| Fills | 1-minute bars, entry and exit at the open of the bar one minute after the clock time (also 0 and 5 minutes) |
| Periods | out of sample 2021-01-01 to 2026-11-13 (end of data), same excluding 2022, 2023 onward, each calendar year |
| Reference sizing | author's `SIZE_TIMES = 1.0`, compounding, with our costs and delay |

Interpretations made before the run (stated so they can be challenged): "base cost" in rule 4 is the all-in cost
including slippage (1.2 / 1.7 pips, so the bar is 1.8 / 2.55); "max drawdown under 15% of $10,000" is $1,500 measured on
the closed-trade equity curve; the bootstrap rule uses weekly blocks (monthly also shown); the 90% interval is a
bootstrap of the mean (the t-statistic is shown next to it).
"""

METHOD = """## How it was run

- **Engine** (`rerun/engine.py`) imports the author's `repo/strategies/claude.py` and uses its own functions for every
  rule: trade list and clock times (`TRADES`, `utc_of`, `minute_of`), settlement days (`settlement_day`), the signal
  test and the switch's paper record (`paper_result`, `cost_bp`, `SWITCH`), and the stop rule. Costs for the switch
  are changed by pointing the module's cost constants at our cost, as the audit's wrappers did. Nothing in `repo/` was
  edited. The engine only decides where fills happen (5-minute bars like the judge, or 1-minute bars with a delay)
  and how costs are charged.
- **Baseline check** (`rerun/baseline_check.py`): the engine set to the author's settings (5-minute fills, all three
  legs, 0.1 pip + $3.50/lot, SIZE_TIMES 2.26, compounding) against the unmodified judge rerun on the same data
  (`results/rerun_baseline/`, identical to the audit's `results/unseen/` trade file).
- **1-minute data** (`rerun/build_m1.py`): the audit's own HistData pipeline with its clock fix (`audit/build_data.py`),
  kept at 1 minute. With zero delay the 1-minute fills equal the 5-minute fills (entry prices identical on every trade;
  15 euro exits differ by one bar on the 2023 data-gap days).
- **Metrics** (`rerun/run_config.py`): pips are net of all costs; USD uses $10 a pip per lot on EURUSD and 1,000 yen a
  pip per lot converted at the exit price on USDJPY. Drawdown is on the closed-trade equity curve from $10,000 (the %
  in the tables is of the running peak). "Top 5% share" is the net profit of the best 5% of trades divided by the total
  net profit: above 100% means the other 95% of trades lose money together; blank when the total is negative.
  Break-even is the all-in cost at which mean net pips is zero, with the switch recharged at that cost. The bootstrap
  draws whole calendar weeks (or months) of base-case P&L, including empty weeks, to build 20,000 one-year paths.
"""

LIMITS = """## What I could not do, and caveats

- **Real OANDA spreads at these exact times are unknown.** OANDA does not publish USDJPY or time-of-day spreads; the
  base case uses the agreed assumptions. The Dukascopy measurement is an ECN-style feed and is a floor, not OANDA.
- **Fill latency is modelled in whole minutes.** HistData has no seconds. The tick sample shows how much of the fix
  move goes in the first seconds, but only a demo account can measure OANDA's real fill time and price.
- **Tick sample is small** because the public Dukascopy feed throttled to roughly one file a minute; see the stretch
  section for the count. It was fetched sequentially, one request at a time, with pauses and backoff.
- Same data limits as the audit: HistData has hour-long gaps from February to July 2023 (about 20 yen signals lost),
  data ends 2026-11-13, and the data is bid-only, so the spread is charged as a flat cost per trade.
- Intraday drawdown (open trades marked to market) is not in the fixed-lot numbers; trades last 35 minutes to 4 hours
  and stops are rare (1 stop in the period, on the euro leg), so the difference is small.
- The safety switch can make results non-monotonic in cost (a higher cost switches the euro leg off during bad
  stretches), which is why some cells of the cost grid improve with cost. The switch never rescues the verdict.
"""

REPRO = """## Reproduce

```bash
cd forex && bash audit/run_judge.sh rerun_baseline repo/strategies/claude.py data_histdata --from 2021-01-01
```

```bash
cd forex/rerun && python build_m1.py && python baseline_check.py
```

```bash
cd forex/rerun && python fetch_ticks.py 70 && python -I tick_spreads.py
```

```bash
cd forex/rerun && python run_config.py out/measured_spreads.json && python delay0_info.py && python build_report.py
```

Files: `rerun/` (scripts), `rerun/out/` (`tables.md`, `metrics.csv`, `cost_grid.csv`, `verdict.json`,
`baseline_check.txt`, `tick_spreads.txt`, `measured_spreads.json`, `delay0_info.txt`), `rerun/cache/` (1-minute bars,
signal tables), `raw/dukascopy_ticks/` (tick hours), `results/rerun_baseline/` (judge rerun).
"""

body = [HEAD,
        "## Baseline check: PASS\n\n```\n" + rd("baseline_check.txt") + "\n```\n\nSame trades, same fill prices, same "
        "net result per leg as the unmodified judge, so every difference below comes from our settings only. (The "
        "drawdown differs because the engine marks equity at trade close and the judge daily.)\n",
        CONFIG, rd("tables.md"),
        "\n## Information only: fills at the exact clock minute (delay 0), base costs\n\nNot used for the verdict "
        "(the base case is fixed at one minute late), shown because it decides the yen leg.\n\n```\n"
        + rd("delay0_info.txt") + "\n```\n",
        "## Stretch: measured spreads (Dukascopy ticks)\n\n" + rd("tick_spreads.txt") + "\n\nThe measured-spread scenario "
        "(table above, after the author's-sizing line) charges the median Dukascopy spread at the exit moment plus 0.2 "
        "slippage, which is the exact round-trip cost of a short on bid prices. It is a lower bound for OANDA Standard.\n",
        METHOD, LIMITS, REPRO]
open(os.path.join(HERE, "..", "RERUN.md"), "w").write("\n".join(body))
print("wrote", os.path.join(HERE, "..", "RERUN.md"))
