"""Reference run: the author's judge and sizing (compounding, SIZE_TIMES as shipped), exact fills, but with OANDA's
measured spreads (others/out/realistic.json, 1-minute-late fill minutes) and OANDA's current financing instead of the
author's costs. Only markets.csv changes, in a copy (others/data_oanda_costs/); the price files are the same.
Also reports how far the author's sizing goes past OANDA Canada's margin limits.
usage: judge_oanda_costs.py  (after realistic.py)
"""
import json
import os
import subprocess

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
SRC, DST = f"{ROOT}/others/data", f"{ROOT}/others/data_oanda_costs"
os.makedirs(DST, exist_ok=True)
R = json.load(open(f"{ROOT}/others/out/realistic.json"))
sp = {k: v["fill_median"] for s in R.values() for k, v in s["spreads"].items()}
nas = pd.read_parquet(f"{ROOT}/others/cache/NAS100_USD_D.parquet")
nas = nas[nas.time >= "2021-01-01"].bid_c.median()

# financing in % a day (judge convention: + is a cost); OANDA rates % a year, 2026-12-18
FIN = {"US500": (6.68, -1.68), "DE40": (4.94, 0.06), "JP225": (6.68, -1.68), "XAUUSD": (6.09, -3.78), "QQQ": (6.68, -1.68)}
mk = pd.read_csv(f"{SRC}/markets.csv")
for code, ins in {"US500": "SPX500_USD", "DE40": "DE30_EUR", "JP225": "JP225_USD", "XAUUSD": "XAU_USD"}.items():
    i = mk.market == code
    mk.loc[i, ["spread_fixed", "spread_pct", "commission_usd_per_lot"]] = [sp[ins], 0.0, 0.0]
i = mk.market == "QQQ"
mk.loc[i, ["spread_fixed", "spread_pct"]] = [0.0, sp["NAS100_USD"] / nas * 100]
for code, (lo, sh) in FIN.items():
    i = mk.market == code
    mk.loc[i, ["financing_long_pct_per_day", "financing_short_pct_per_day"]] = [lo / 365, sh / 365]
mk.to_csv(f"{DST}/markets.csv", index=False)
for f in os.listdir(SRC):
    if f != "markets.csv" and not os.path.exists(f"{DST}/{f}"):
        os.symlink(f"{SRC}/{f}", f"{DST}/{f}")
print(mk[mk.market.isin(list(FIN))].to_string(index=False))

# OANDA Canada margin (account instruments endpoint): max trade value = account / margin rate
MAXLEV = {"US500": 1 / 0.12, "DE40": 1 / 0.18, "JP225": 1 / 0.17, "XAUUSD": 1 / 0.22, "QQQ": 1 / 0.12}
out = {}
for s in ("chatgpt", "gemini", "grok"):
    label = f"others_oanda_costs_{s}"
    subprocess.run(["bash", f"{ROOT}/audit/run_judge.sh", label, f"{ROOT}/repo/strategies/{s}.py", DST,
                    "--from", "2021-01-01", "--to", "2026-11-28"], check=True, capture_output=True)
    summ = json.load(open(f"{ROOT}/results/{label}/{s}/summary.json"))["overall"]
    # size of each trade in the author's unmodified run, as a multiple of the account value at the previous daily mark
    base = f"{ROOT}/results/others_oos_{s}/{s}"
    tr = pd.read_csv(f"{base}/trades.csv")
    eq = pd.read_csv(f"{base}/equity_daily.csv")
    eqs = pd.Series(eq.account_value.values, index=pd.to_datetime(eq.time_utc))
    fx = pd.read_csv(f"{SRC}/fx_daily.csv")
    fxs = {c: pd.Series(fx[c].values, index=pd.to_datetime(fx.date)) for c in ("EUR", "JPY")}
    lev, over = [], 0
    for t in tr.itertuples():
        ts = pd.Timestamp(t.entry_time_utc)
        q = 1.0 if t.market in ("US500", "XAUUSD", "QQQ") else float(fxs["EUR" if t.market == "DE40" else "JPY"].asof(ts))
        e = float(eqs.asof(ts)) if ts >= eqs.index[0] else 10_000.0
        x = t.units * t.entry_price * q / e
        lev.append(x)
        over += x > MAXLEV[t.market]
    lev = pd.Series(lev)
    out[s] = {"judge_oanda_costs": summ, "author_size_x_median": float(lev.median()), "author_size_x_max": float(lev.max()),
              "trades_over_oanda_margin": int(over), "trades": int(len(lev))}
    print(s, f"CAGR {summ['cagr']*100:+.1f}% DD {summ['max_drawdown']*100:.1f}% trades {summ['trades']} | author size "
          f"median {lev.median():.1f}x max {lev.max():.1f}x, over OANDA margin: {over}/{len(lev)}")
json.dump(out, open(f"{ROOT}/others/out/judge_oanda_costs.json", "w"), indent=1)
