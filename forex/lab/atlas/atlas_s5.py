"""Tokyo-fix S5 spread profile for USD_JPY on signal (gotobi) days 2021+: from cache/s5_yen_short.parquet."""
import pandas as pd, numpy as np
d = pd.read_parquet("cache/s5_yen_short.parquet")
d["sp"] = (d.ask_o - d.bid_o) / 0.01
d["hm"] = d.time.dt.strftime("%H:%M")
d["sec"] = d.time.dt.hour * 3600 + d.time.dt.minute * 60 + d.time.dt.second - 3300  # seconds after 00:55:00
d["year"] = d.time.dt.year
out = {}
def row(g): return pd.Series({"median": g.sp.median(), "mean": g.sp.mean(), "p90": g.sp.quantile(.9), "n": len(g)})
rows = []
for lab, a, b in [("00:50-00:54", -300, -1), ("00:55:00-00:55:04", 0, 4), ("00:55:05-00:55:14", 5, 14), ("00:55:15-00:55:29", 15, 29),
                  ("00:55:30-00:55:59", 30, 59), ("00:56", 60, 119), ("00:57-00:59", 120, 299), ("01:00-01:29", 300, 2099),
                  ("01:30:00-01:30:04", 2100, 2104), ("01:30:05-01:30:59", 2105, 2159), ("01:31-01:39", 2160, 2999)]:
    g = d[(d.sec >= a) & (d.sec <= b)]
    rows.append(row(g).rename(lab))
t = pd.DataFrame(rows)
ent = d[(d.sec >= 0) & (d.sec <= 4)].groupby("year").sp.median()
print(t.round(2).to_markdown()); print(ent.round(2).to_dict())
open("out/tokyo_s5.md", "w").write("USD_JPY S5 open spread (pips) on signal days 2021-2026\n\n" + t.round(2).to_markdown() + "\n\nMedian spread 00:55:00-00:55:04 by year: " + str(ent.round(2).to_dict()) + "\n")
