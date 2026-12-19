# audit

Reproduces the contest result with the author's judge (unmodified, from `../repo/`) and stress-tests it.
Write-up: `../REPORT.md`.

| Script | Does |
| --- | --- |
| `download_histdata.py`, `build_data.py histdata` | Download HistData 1-minute bid bars, fix the DST clock, build 5-minute bars in the judge's format |
| `histdata_clock.py`, `compare_sources.py`, `download_dukascopy.py` | Prove the clock fix and check bars against Dukascopy |
| `run_judge.sh` | Run the judge on a strategy and data folder, outputs under `../results/<label>/` |
| `analyze_trades.py`, `edge_scan.py` | Per-leg edge in pips, train vs unseen, placebo days, entry time shifts |
| `cost_sweep.py`, `variants.py` | Rerun under other costs and sizes through small wrapper strategies (generated into `scenarios/`, git-ignored) |
| `risk.py`, `data_sanity.py` | Block bootstrap of drawdowns; data gaps and integrity |

Tests: `python -m pytest -q tests` (synthetic data, no network).
