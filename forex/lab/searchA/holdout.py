"""HOLDOUT (2024-01-01 to today), run ONCE for the final (nearest-miss) candidates, plus full-period rule check."""
from gotobi import *
days = days_s5(2005, 2026)
G = sorted(d for d in gotobi_days(2005, 2026) if str(d) in days)
N = ntrials()
CANDS = {"C1 gotobi short 09:55:00 signal": dict(off_s=0), "C2 gotobi short 09:54:50 signal": dict(off_s=-10)}
for name, base in CANDS.items():
    print(f"\n=== {name} (market sell, fill >= delay after signal, exit 10:30 market, stop 20 pips) ===")
    for dl in [5, 15, 60]:
        tr = run(short_fix, days, G, delay_s=dl, **base)
        P_ = periods(tr)
        mh = summarize(P_["hold"]); 
        if dl == 5: log_trial("1-gotobi", f"{name} delay {dl}s", "holdout", mh)
        print(f"delay {dl:2d}s HOLDOUT {fmt(mh)}")
        if dl == 5:
            mall = summarize(tr)
            print(f"           FULL 2005-2026 {fmt(mall)}  haircut t (N={N}) {haircut_t(mall['t'], N):+.2f}")
            f = tr[tr.filled]
            print("           net pips by year:", f.groupby(pd.to_datetime(f.date).dt.year).net_pips.mean().round(2).to_dict())
            print("           gross by year:", f.groupby(pd.to_datetime(f.date).dt.year).gross_pips.mean().round(2).to_dict())
            print("           stops hit:", (f.reason == "stop").sum())
            tr.to_csv(f"trades_{name.split()[0]}.csv", index=False)
