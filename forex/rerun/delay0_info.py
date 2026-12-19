"""Information only (does not change the verdict): the go / no-go numbers if fills were at the exact clock minute
(delay 0), everything else as the base case.   python delay0_info.py"""
import run_config as R

for L in R.LEGS2:
    t = R.trades(delay=0, legs=(L,))
    vals = []
    for per in ("OOS 2021-2026", "OOS excl. 2022", "2023 onward"):
        p, _ = R.period(t, per)
        _, lo, hi = R.ci_mean(p.net_pips)
        vals.append(f"{per}: {p.net_pips.mean():+.2f} [{lo:+.2f}, {hi:+.2f}] n={len(p)}")
    print(f"{L} delay 0: " + "; ".join(vals) + f"; break-even {R.breakeven(L, delay=0):.2f} pips")
for d in (0, 1):
    t, y = R.period(R.trades(delay=d), "OOS 2021-2026")
    m = R.metrics(t, y, 0.3)
    b = R.bootstrap(t, 0.3, "W", 5000)
    print(f"portfolio delay {d}, 0.3 lot: {m['pct_yr']:+.1f}%/yr, max DD ${m['dd_usd']:,.0f}, P(losing year) {b['p_loss']*100:.1f}%")
