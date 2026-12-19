# forex: the contest audit and the forex searches

Start with `REPORT.md` (does Claude's contest strategy reproduce, and how sensitive is it) and `RERUN.md` (the same
trades under a real retail configuration, judged by 12 rules fixed before the run).

| Folder | Role |
| --- | --- |
| `fetch_original.sh` | Clones the original contest repo at the audited commit into `repo/` (git-ignored) |
| `audit/` | Data pipeline and the audit runs on the author's unmodified judge |
| `rerun/` | Our trade-level engine, validated against the judge, for retail costs and fill delay |
| `results/` | Summaries of the audit runs |
| `others/`, `OTHERS.md` | Audit of the ChatGPT, Gemini and Grok entries |
| `lab/` | Measured OANDA costs (`atlas`) and three searches for any retail-tradeable FX edge (`searchA`, `B`, `C`) |
| `demo-logger/` | Practice-account bot that logs real fill times and prices for the nearest-miss trade |
| `docs/` | Broker and API research, and our claims table for the video |

Data is not included: see `../DATA.md`.
