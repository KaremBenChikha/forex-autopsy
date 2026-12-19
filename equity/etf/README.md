# etf: tactical ETF allocation vs SPY

Verdict and method: `FINDINGS.md` (full idea table also in `table.md`). Every evaluation: `trials.csv`. The holdout
set was declared in `holdout_declaration.txt` before any holdout run; runs in `holdout_log.csv`.

Code in `src/`: `bt.py` (backtester and costs), `strats.py` (strategies), `exp.py` (design, validation, holdout
runs), `analysis.py`, `robust.py`, `table.py`, `fetch.py`. Tests: `python -m pytest -q tests`.
