# others: the ChatGPT, Gemini and Grok entries

Audit and realistic rerun of the other three contest strategies (none of them trades forex). Write-up and all tables:
`../OTHERS.md`.

| Script | Does |
| --- | --- |
| `fetch.py` | OANDA daily and 1-minute candles for the instruments they trade (practice token, read-only) |
| `build_data.py` | Builds the author's file format from OANDA bid candles and Yahoo QQQ (`build_data.py m5` for 5-minute bars) |
| `realistic.py` | Refills every judge trade on 1-minute candles: delay, measured spreads, financing, fixed notional |
| `judge_oanda_costs.py` | Reference: the author's judge and sizing with OANDA costs |
| `build_report.py` | Renders `out/tables.md` |

Judge runs land in `../results/others_*` (summaries published). Tests: `python -m pytest -q tests`.
