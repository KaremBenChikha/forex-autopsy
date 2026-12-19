# rerun

The go/no-go rerun under a retail configuration: two legs, fixed lots, OANDA Standard spreads plus slippage, fills
one minute after the signal. Write-up: `../RERUN.md` (built by `build_report.py`).

| Script | Does |
| --- | --- |
| `engine.py` | Trade engine that takes every rule from the author's `claude.py` and only changes fills and costs |
| `baseline_check.py` | Proves the engine matches the judge trade for trade at the author's settings |
| `build_m1.py` | Caches the clock-fixed 1-minute bars |
| `run_config.py` | All tables: per leg and lot, by year, fill delay, cost grid, break-even, bootstrap, the 12 rules |
| `fetch_ticks.py`, `tick_spreads.py` | Dukascopy tick sample: spreads at the exact moments and the move lost per second late |
| `delay0_info.py`, `build_report.py` | Zero-delay information case; assembles `RERUN.md` |

`out/` holds the generated tables. Tests: `python -m pytest -q tests`.
