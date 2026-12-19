"""Baseline check: the rerun engine, set to the author's settings, must give the judge's unseen-years result.

    python baseline_check.py

Author settings: 5-minute fills, no delay, all three legs, author's costs (0.1 pip + $3.50/lot), SIZE_TIMES 2.26,
compounding, switch on. Compared trade by trade to the unmodified judge's run (results/rerun_baseline/claude/).
"""
import json

import numpy as np
import pandas as pd

import engine as E
import claude

JUDGE = f"{E.ROOT}/results/rerun_baseline/claude"


def author_portfolio(sig, size_times, spread_pips, comm_per_unit, start=E.OOS_START, legs=None, extra_pips=None):
    """Compounding account with the author's sizing: size% = weight x 629 x size_times x 10 / daily move.
    spread_pips / extra_pips are per pair (pips): the spread is paid like the judge (buy at bid+spread, short exit at
    ask); extra_pips (slippage, stop slippage) is charged on top per trade."""
    fx = pd.read_csv(f"{E.ROOT}/data_histdata/fx_daily.csv", parse_dates=["date"]).set_index("date")["JPY"]
    rows = []
    for tag, g in sig.groupby("tag"):
        if legs and tag not in legs:
            continue
        g = g[g.entry_time >= start]
        rows.append(g[g.on])
    t = pd.concat(rows).sort_values("entry_time")
    eq = 10000.0
    out = []
    for r in t.itertuples():
        row = E.LEGS[r.tag]
        sp = spread_pips[r.pair] * E.PIP[r.pair]
        size = row[6] * 629.0 * size_times * 10.0 / row[7]
        q = 1.0 if r.pair == "EURUSD" else float(fx[fx.index < r.entry_time.normalize()].iloc[-1])
        px_in = r.p_in + (sp if r.side > 0 else 0.0)
        px_out = r.p_out + (0.0 if r.side > 0 else sp)
        units = eq * size / 100.0 / (px_in * q)
        comm = units * comm_per_unit
        extra = (extra_pips or {}).get(r.pair, 0.0) + (r.stop_extra if "stop_extra" in t else 0.0)
        gross = r.side * units * (px_out - px_in) * q - extra * E.PIP[r.pair] * units * q
        eq += gross - comm
        out.append(dict(tag=r.tag, entry_time=r.entry_time, units=units, entry_price=px_in, exit_price=px_out,
                        net_usd=gross - comm, equity=eq, stopped=r.stopped))
    return pd.DataFrame(out)


def main():
    sig = E.all_signals("M5", 0)
    sig["on"] = False
    for tag, idx in sig.groupby("tag").groups.items():
        sig.loc[idx, "on"] = E.switch_on(sig.loc[idx])            # author's costs in the paper record
    mine = author_portfolio(sig, 2.26, {"EURUSD": 0.1, "USDJPY": 0.1}, claude.COMMISSION)
    j = pd.read_csv(f"{JUDGE}/trades.csv", parse_dates=["entry_time_utc"])
    j["tag"] = j.tag.str.split(" ").str[0]
    m = mine.merge(j, left_on=["tag", "entry_time"], right_on=["tag", "entry_time_utc"], how="outer",
                   indicator=True, suffixes=("", "_j"))
    both = m[m._merge == "both"]
    px_diff = np.maximum(abs(both.entry_price - both.entry_price_j), abs(both.exit_price - both.exit_price_j))
    years = (pd.Timestamp("2026-11-13") - E.OOS_START).days / 365.25
    eqc = np.concatenate([[10000.0], mine.equity.to_numpy()])
    dd = (1 - eqc / np.maximum.accumulate(eqc)).max()
    summ = json.load(open(f"{JUDGE}/summary.json"))["overall"]
    lines = [
        "BASELINE CHECK (author settings, unseen 2021-01-01 to 2026-11-13)",
        f"trades: engine {len(mine)}  judge {len(j)}  matched {len(both)}  engine-only {int((m._merge=='left_only').sum())}"
        f"  judge-only {int((m._merge=='right_only').sum())}",
        f"fill prices: max abs difference on matched trades {px_diff.max():.6g}  (0 = identical)",
        f"stops: engine {int(mine.stopped.sum())}  judge {int((j.reason=='stop').sum())}",
        f"per leg count engine / judge: " + ", ".join(
            f"{k} {int((mine.tag==k).sum())}/{int((j.tag==k).sum())}" for k in E.LEGS),
        f"end value: engine ${mine.equity.iloc[-1]:,.0f}  judge ${summ['end_value']:,.0f}",
        f"CAGR: engine {((mine.equity.iloc[-1]/1e4)**(1/years)-1)*100:+.1f}%  judge {summ['cagr']*100:+.1f}%   "
        f"(equity is marked at trade close, the judge daily; same trades)",
        f"max DD (closed trades): engine {dd*100:.1f}%  judge {summ['max_drawdown']*100:.1f}% (daily, intraday open P&L)",
        f"net USD per leg engine / judge: " + ", ".join(
            f"{k} {mine[mine.tag==k].net_usd.sum():,.0f}/{j[j.tag==k].net_result_usd.sum():,.0f}" for k in E.LEGS),
    ]
    txt = "\n".join(lines)
    print(txt)
    open(f"{E.HERE}/out/baseline_check.txt", "w").write(txt + "\n")
    m[m._merge != "both"][["tag", "entry_time", "entry_time_utc", "_merge"]].to_csv(f"{E.HERE}/out/baseline_unmatched.csv", index=False)


if __name__ == "__main__":
    main()
