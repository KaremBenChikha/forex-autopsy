# searchA: calendar, fix and clock-driven flows

Tokyo gotobi fix, London 16:00 fix, month-end rebalancing, European-hours drift, at OANDA bid/ask with fill delays.
Verdict and every idea: `FINDINGS.md`. Every evaluation: `trials.csv`. Script outputs: `out_*.txt`.

Core code: `lib.py` (data, gotobi calendar, fills), `clock.py`, `gotobi.py`. Each `idea*.py`, `monthend.py`,
`validate.py`, `holdout.py` is one logged run. Tests: `python -m pytest -q tests`.
