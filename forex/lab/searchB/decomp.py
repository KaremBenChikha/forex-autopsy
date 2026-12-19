"""Cost decomposition on DESIGN: textbook (mid fills, interbank rate diff, no markup, no stops) -> + spread/slippage
-> + OANDA markup -> + stops (= the protocol net). Each step logged as a trial."""
from engine import *
from strategies import *
d = load_all(); SIG = to_exec(ewm_vol(closes()))
cases = {
 "trend_ma50_200_maj9": (trend_ma(MAJ9, 50, 200), dict(trail=True)),
 "trend_breakout100_50_maj9": (trend_breakout(MAJ9, 100, 50), dict(trail=True)),
 "carry_xs3": (xs_book(carry_score(1), 3, 3), dict(trail=False)),
 "carry_xs3_audjpy100": (xs_book(carry_score(1), 3, 3).mul(riskoff_filter("audjpy100"), axis=0), dict(trail=False)),
 "mom_xs_12_1": (xs_book(mom_score(252, 21), 3, 3), dict(trail=False)),
 "value_xs_5y": (xs_book(value_score(1260), 3, 3), dict(trail=False)),
}
rows = []
for name, (Wc, kw) in cases.items():
    W = to_exec(Wc)
    out = []
    for step, sk in [("textbook", dict(cost_mult=0, markup_mult=0, stop_k=0)), ("+spread", dict(markup_mult=0, stop_k=0)),
                     ("+markup", dict(stop_k=0)), ("+stops(net)", dict(stop_k=5.0))]:
        res, m = run(name + "|" + step, sk | kw, W, "DESIGN", sigma=SIG, **(kw | sk))
        out.append(m["cagr"] * 100)
        last = m
    print(f"{name:28s} " + "  ".join(f"{s}:{v:6.2f}%" for s, v in zip(["textbook", "+spread", "+markup", "+stops"], out))
          + f"   (rate diff earned/y {last['fin_py']*100+last['markup_py']*100:5.2f}%, markup/y {last['markup_py']*100:4.2f}%)", flush=True)
