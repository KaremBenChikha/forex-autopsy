"""Rebuild the full metrics table from trials.csv (same specs, log=False: no new trials). Output: results_table.csv"""
import csv, json, math
import pandas as pd
from statistics import NormalDist
import hyp
rows = list(csv.DictReader(open("trials.csv")))
ntr = len(rows)
tcrit = NormalDist().inv_cdf(1 - 0.05 / (2 * ntr))
out = []
for r in rows:
    if r["note"].startswith("INVALID") or r["period"] == "design_sub":
        continue
    h, ins = r["idea"].split()
    kw = json.loads(r["params"])
    m1, m5, _ = hyp.run(h, ins, r["period"], log=False, **kw)
    rule = dict(
        ret8=m1["cagr"] >= 0.08, dd15=m1["maxdd"] <= 0.15, years70=m1["pos_years"] >= 0.70,
        t25=m1["t"] > 2.5, t_haircut=m1["t"] > max(2.0, tcrit), be15=m1["be_mult"] >= 1.5, wo_best5=m1["wo_best5"] > 0)
    out.append(dict(hyp=h, pair=ins, params=r["params"], period=r["period"], note=r["note"].split(" | ")[0],
                    n=m1["n"], per_yr=round(m1["per_yr"]), fill=round(m1["fill"], 2), net=round(m1["pips"], 2),
                    gross=round(m1["gross"], 2), cost=round(m1["cost"], 2), pct_yr=round(100 * m1["cagr"], 1),
                    maxdd=round(100 * m1["maxdd"], 1), t=round(m1["t"], 2), pos_years=round(m1["pos_years"], 2),
                    be=round(m1["be_mult"], 2), wo_best5=round(m1["wo_best5"], 3), avg_lev=round(m1["avg_lev"], 2),
                    d5_net=round(m5["pips"], 2), d5_pct=round(100 * m5["cagr"], 1),
                    rules_failed=",".join(k for k, v in rule.items() if not v) or "none"))
pd.DataFrame(out).to_csv("results_table.csv", index=False)
print("trials", ntr, "bonferroni t", round(tcrit, 2))
