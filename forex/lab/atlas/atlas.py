"""Spread atlas from OANDA M1 BA candles (candle close ask - bid, pips). Writes out/*.csv and out/atlas_tables.md."""
import sys, os
FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
sys.path.insert(0, (FOREX + "/lab/common"))
import oanda_data as o, pandas as pd, numpy as np
PAIRS = "EUR_USD USD_JPY GBP_USD AUD_USD USD_CAD USD_CHF NZD_USD EUR_JPY GBP_JPY EUR_GBP".split()
q90 = lambda x: x.quantile(0.9)
H, Y, W = {}, {}, {}
allstats = {}
WIN = {  # name: (tz, start HH:MM, end HH:MM inclusive)
    "tokyo_0030_0135_utc": ("UTC", "00:30", "01:35"), "london_0700_0800": ("Europe/London", "07:00", "08:00"),
    "london_1200_1300": ("Europe/London", "12:00", "13:00"), "london_1530_1630_fix": ("Europe/London", "15:30", "16:30"),
    "rollover_2100_2300_utc": ("UTC", "21:00", "22:59"), "rollover_ny_1630_1730": ("America/New_York", "16:30", "17:30")}
prof = {k: {} for k in WIN}
for p in PAIRS:
    d = o.load(p, "M1", "2021-01-01", verbose=False)
    d = d[d.spread_pips >= 0]
    s = d.set_index("time").spread_pips
    allstats[p] = s.agg(["median", "mean", q90, "count"]).rename({"<lambda>": "p90"})
    g = s.groupby(s.index.hour)
    H[p] = pd.DataFrame({"median": g.median(), "mean": g.mean(), "p90": g.quantile(0.9)})
    g = s.groupby(s.index.year)
    Y[p] = pd.DataFrame({"median": g.median(), "mean": g.mean(), "p90": g.quantile(0.9)})
    for k, (tz, a, b) in WIN.items():
        loc = s.index.tz_convert(tz)
        mod = (loc.hour * 60 + loc.minute).to_numpy()
        a_, b_ = int(a[:2]) * 60 + int(a[3:]), int(b[:2]) * 60 + int(b[3:])
        m = (mod >= a_) & (mod <= b_)
        gg = s[m].groupby(mod[m])
        prof[k][p] = pd.DataFrame({"median": gg.median(), "mean": gg.mean(), "p90": gg.quantile(0.9)})
        prof[k][p].index = [f"{i // 60:02d}:{i % 60:02d}" for i in prof[k][p].index]
    print(p, len(d), flush=True)
os.makedirs("out", exist_ok=True)
pd.concat(H, axis=1).to_csv("out/by_hour_utc.csv"); pd.concat(Y, axis=1).to_csv("out/by_year.csv")
for k in WIN: pd.concat(prof[k], axis=1).to_csv(f"out/profile_{k}.csv")
pd.DataFrame(allstats).T.to_csv("out/overall.csv")

def md(df, nd=2): return df.round(nd).to_markdown()
L = []
ov = pd.DataFrame(allstats).T
L.append("### Overall M1 candle spread, 2021-01 to now (pips)\n\n" + md(ov[["median", "mean", "p90"]]) + "\n")
L.append("### Median spread by UTC hour (pips)\n\n" + md(pd.DataFrame({p: H[p]["median"] for p in PAIRS}).T, 1) + "\n")
L.append("### 90th percentile spread by UTC hour (pips)\n\n" + md(pd.DataFrame({p: H[p]["p90"] for p in PAIRS}).T, 1) + "\n")
for st in ("median", "mean", "p90"):
    L.append(f"### {st} spread by year (pips)\n\n" + md(pd.DataFrame({p: Y[p][st] for p in PAIRS}).T, 2) + "\n")
for k in WIN:   # compact: every 5th minute for median and p90
    t = pd.concat({p: prof[k][p]["median"] for p in PAIRS}, axis=1)
    t9 = pd.concat({p: prof[k][p]["p90"] for p in PAIRS}, axis=1)
    sel = [i for i in t.index if int(i[-2:]) % 5 == 0]
    L.append(f"### Minute profile {k}, median (every 5th minute; all minutes in out/profile_{k}.csv)\n\n" + md(t.loc[sel].T, 2) + "\n")
    L.append(f"### Minute profile {k}, 90th pct (same minutes)\n\n" + md(t9.loc[sel].T, 2) + "\n")
open("out/atlas_tables.md", "w").write("\n".join(L))
