"""Movement-per-cost and hour-of-day return map, DESIGN period only (2010-2020), H1 bid/ask (spread = quoted spread at the hour's first tick).
Hour = London local hour (DST-aware). Output: map_hours.csv, map_summary.md"""
import sys
import numpy as np, pandas as pd
from lib import load, pip, DESIGN

PAIRS = "EUR_USD GBP_USD USD_JPY AUD_USD USD_CAD USD_CHF NZD_USD EUR_JPY GBP_JPY EUR_GBP EUR_CHF AUD_NZD".split()
PAIRS = sys.argv[1:] or PAIRS
rows = []
for ins in PAIRS:
    df = load(ins, "H1", *DESIGN)
    p = pip(ins)
    df["mid_o"] = (df.bid_o + df.ask_o) / 2
    df["mid_c"] = (df.bid_c + df.ask_c) / 2
    df["mid_h"] = (df.bid_h + df.ask_h) / 2
    df["mid_l"] = (df.bid_l + df.ask_l) / 2
    df["spr"] = (df.ask_o - df.bid_o) / p
    ldn = df.time.dt.tz_convert("Europe/London")
    df["hkey"] = ldn.dt.floor("h")
    df["hour"] = ldn.dt.hour
    df["dow"] = ldn.dt.dayofweek
    g = df.rename(columns={"mid_o": "o", "mid_c": "c", "mid_h": "h", "mid_l": "l"}).set_index("hkey")
    g["ret_bp"] = (g.c / g.o - 1) * 1e4
    g["mv"] = (g.c - g.o).abs() / p
    g["rng"] = (g.h - g.l) / p
    g["yr"] = g.index.year
    for h, x in g.groupby("hour"):
        r = x.ret_bp
        rows.append(dict(pair=ins, hour=h, n=len(x), ret_bp=r.mean(), t=r.mean() / r.std() * np.sqrt(len(r)),
                         pos_yrs=(x.groupby("yr").ret_bp.mean() > 0).mean(), absmove=x.mv.mean(), range=x.rng.mean(),
                         spread=x.spr.median(), spread_p90=x.spr.quantile(0.9),
                         move_per_cost=x.mv.mean() / (x.spr.median() + 0.2), range_per_cost=x.rng.mean() / (x.spr.median() + 0.2)))
    print(ins, "done", flush=True)
m = pd.DataFrame(rows)
m.to_csv("map_hours.csv", index=False)
