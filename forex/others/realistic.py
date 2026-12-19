"""Realistic rerun of the ChatGPT, Gemini and Grok contest strategies at OANDA.

The signals are the author's: every trade comes from the unmodified judge run on OANDA bid data (results/others_oos_*).
This script only changes WHERE the trades are filled and WHAT they cost, the same way rerun/ did for Claude:
  - fills on OANDA 1-minute bid candles, at the open of the minute `delay` minutes after the judge's fill moment
    (0 = exact minute, 1 = base case, 5); stop losses are resting orders, filled at their price (or the open if gapped),
    checked minute by minute between entry and exit
  - cost = one flat spread per instrument per round trip, the median OANDA spread measured at this strategy's own
    fill minutes (2021-01 to 2026-11, before the 2026-12-07 feed break, see lab/atlas/ATLAS.md); "actual" mode fills
    at the candle's own ask/bid instead
  - overnight financing at OANDA's current rates (account instruments endpoint, 2026-12-18), charged at 17:00 New York,
    Friday x3 for indices, Wednesday x3 for gold
  - $10,000 account, fixed notional $10,000 a trade (1x, Grok: 1/3, 2/3 or 3/3 of it), no compounding
Grok's QQQ trades are executed on NAS100_USD at the QQQ open (9:30 New York) of the fill day.

usage: realistic.py   -> others/out/realistic_*.csv, others/out/tables.md, others/out/realistic.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
sys.path.insert(0, f"{ROOT}/lab/common")
import oanda_data as o  # noqa: E402

OUT = f"{ROOT}/others/out"
os.makedirs(OUT, exist_ok=True)
NY = "America/New_York"
OOS0, OOS1 = pd.Timestamp("2021-01-01", tz="UTC"), pd.Timestamp("2026-11-28", tz="UTC")
NOTIONAL = 10_000.0
START = 10_000.0
# OANDA financing, % a year of the trade value (negative = a cost to the holder), fetched 2026-12-18
FIN_LONG = {"SPX500_USD": -6.68, "DE30_EUR": -4.94, "JP225_USD": -6.68, "XAU_USD": -6.09, "NAS100_USD": -6.68}
TRIPLE = {"XAU_USD": 2}  # weekday charged three times (Mon=0): Wednesday for gold, Friday (4) for indices

STRATS = {
    "chatgpt": {"run": "others_oos_chatgpt/chatgpt", "map": {"US500": "SPX500_USD", "DE40": "DE30_EUR"}},
    "gemini": {"run": "others_oos_gemini/gemini", "map": {"US500": "SPX500_USD", "JP225": "JP225_USD", "XAUUSD": "XAU_USD"}},
    "grok": {"run": "others_oos_grok/grok", "map": {"QQQ": "NAS100_USD"}},
}
SESSION = {"US500": (NY, 9 * 60 + 30), "DE40": ("Europe/Berlin", 9 * 60)}  # ChatGPT's opening times

_M1 = {}


def m1(ins):
    if ins not in _M1:
        d = o.load(ins, "M1", "2020-12-01", "2026-12-01", verbose=False)
        d = d[d.time < pd.Timestamp("2026-12-04", tz="UTC")].drop_duplicates("time").sort_values("time")
        _M1[ins] = {"t": d.time.values.astype("datetime64[ns]").astype("int64"),
                    **{k: d[k].to_numpy("float64") for k in ("bid_o", "bid_h", "bid_l", "bid_c", "ask_o", "ask_h", "ask_l", "ask_c")}}
    return _M1[ins]


def fx_eur():
    fx = pd.read_csv(f"{ROOT}/others/data/fx_daily.csv")
    return pd.Series(fx.EUR.values, index=pd.to_datetime(fx.date))


EUR = None


def q_usd(ins, ts):
    global EUR
    if not ins.endswith("_EUR"):
        return 1.0
    if EUR is None:
        EUR = fx_eur()
    return float(EUR.asof(ts.tz_convert(NY).tz_localize(None).normalize() - pd.Timedelta(days=1)))


def ns(ts):
    return pd.Timestamp(ts).value


def nominal_times(name, tr):
    """Judge fill moment of the entry, and of the strategy's own exit (None when the judge exit was a stop)."""
    e = pd.Timestamp(tr.entry_time_utc, tz="UTC")
    x = None if pd.isna(tr.exit_time_utc) else pd.Timestamp(tr.exit_time_utc, tz="UTC")
    if name == "grok":  # QQQ bar stamped 17:00 NY the day before; its open is 9:30 NY of the trading day
        def qqq_open(ts):
            d = (ts.tz_convert(NY) + pd.Timedelta(hours=12)).normalize()
            return (d + pd.Timedelta(hours=9, minutes=30)).tz_convert("UTC")
        return qqq_open(e), (None if x is None else qqq_open(x)), "strategy" if x is not None else "end"
    if name == "chatgpt":
        zone, minute = SESSION[tr.market]
        day = e.tz_convert(zone).normalize()
        tx = (day + pd.Timedelta(minutes=minute + 150)).tz_convert("UTC")
        return e, tx, "strategy"
    # gemini: daily bars; a stopped trade is followed to the end of the judge's stop bar, then closed at the next open
    if tr.reason == "stop":
        return e, x + pd.Timedelta(days=1), "stop_bar"
    return e, x, "strategy" if x is not None else "end"


def fill_index(M, t_ns, delay):
    i = int(np.searchsorted(M["t"], t_ns, side="left"))  # first quoted minute at or after the nominal moment
    if i >= len(M["t"]):
        return None
    if delay:
        i = int(np.searchsorted(M["t"], M["t"][i] + delay * 60_000_000_000, side="left"))
    return i if i < len(M["t"]) else None


def measure_spread(name, trades, delay=1):
    """Median OANDA spread (ask open minus bid open) at this strategy's fill minutes, per instrument, OOS."""
    out = {}
    for mk, ins in STRATS[name]["map"].items():
        M = m1(ins)
        idx = []
        for tr in trades[trades.market == mk].itertuples():
            e, x, _ = nominal_times(name, tr)
            for t in (e, x):
                if t is not None and t < pd.Timestamp("2026-12-04", tz="UTC"):
                    i = fill_index(M, ns(t), delay)
                    if i is not None:
                        idx.append(i)
        sp = M["ask_o"][idx] - M["bid_o"][idx]
        allsp = M["ask_c"] - M["bid_c"]
        out[ins] = {"fill_median": float(np.median(sp)), "fill_p90": float(np.percentile(sp, 90)), "n": len(idx),
                    "all_hours_median": float(np.median(allsp)), "all_hours_p90": float(np.percentile(allsp, 90))}
    return out


def daily_marks(t0, t1):
    days = pd.date_range(t0.tz_convert(NY).normalize(), t1.tz_convert(NY).normalize() + pd.Timedelta(days=1), freq="D")
    marks = (days + pd.Timedelta(hours=17))
    marks = marks[(marks.weekday < 5)]
    return marks.tz_convert("UTC")


def simulate(name, trades, delay, spread, mode="flat", fin=True):
    """One pass over the judge's trades. spread: {instrument: price units} used in mode 'flat'."""
    rows = []
    for tr in trades.itertuples():
        ins = STRATS[name]["map"][tr.market]
        M = m1(ins)
        e, x, kind = nominal_times(name, tr)
        if e >= OOS1 or e < OOS0:
            continue
        i = fill_index(M, ns(e), delay)
        if i is None:
            continue
        side = 1 if tr.side == "long" else -1
        S = spread[ins] if mode == "flat" else None
        if kind == "end":
            j_end = int(np.searchsorted(M["t"], ns(OOS1), side="left")) - 1
        else:
            j_end = fill_index(M, ns(x), 0 if kind == "stop_bar" else delay)
            if j_end is None:
                j_end = int(np.searchsorted(M["t"], ns(OOS1), side="left")) - 1
        if mode == "flat":
            entry = M["bid_o"][i] + (S if side > 0 else 0.0)
        else:
            entry = M["ask_o"][i] if side > 0 else M["bid_o"][i]
        stop = None if pd.isna(tr.stop) else float(tr.stop)
        exit_px, exit_i, reason = None, j_end, "strategy" if kind != "end" else "end"
        if stop is not None and j_end > i:
            seg = slice(i, j_end)
            if side > 0:
                lo = M["bid_l"][seg]
                hit = np.flatnonzero(lo <= stop)
                if len(hit):
                    k = i + int(hit[0])
                    exit_px, exit_i, reason = min(stop, M["bid_o"][k]) if k > i else min(stop, M["bid_o"][k]), k, "stop"
            else:
                hi = M["bid_h"][seg] + S if mode == "flat" else M["ask_h"][seg]
                op = M["bid_o"][seg] + S if mode == "flat" else M["ask_o"][seg]
                hit = np.flatnonzero(hi >= stop)
                if len(hit):
                    k = int(hit[0])
                    exit_px, exit_i, reason = max(stop, op[k]), i + k, "stop"
        if exit_px is None:
            if kind == "end":
                exit_px = M["bid_c"][j_end] + (S if side < 0 and mode == "flat" else 0.0) if mode == "flat" else (
                    M["bid_c"][j_end] if side > 0 else M["ask_c"][j_end])
            elif kind == "stop_bar":  # stop not reached on our data: close at the next daily open with the delay
                j2 = fill_index(M, ns(x), delay)
                exit_i = j2 if j2 is not None else j_end
                exit_px = None
            if exit_px is None:
                if mode == "flat":
                    exit_px = M["bid_o"][exit_i] + (S if side < 0 else 0.0)
                else:
                    exit_px = M["bid_o"][exit_i] if side > 0 else M["ask_o"][exit_i]
        t_in = pd.Timestamp(M["t"][i], tz="UTC")
        t_out = pd.Timestamp(M["t"][exit_i], tz="UTC")
        weight = (int(tr.tag) / 3.0) if name == "grok" else 1.0
        q = q_usd(ins, t_in)
        units = NOTIONAL * weight / (entry * q)
        pts = side * (exit_px - entry)
        financing = 0.0
        if fin:
            for mk in daily_marks(t_in, t_out):
                if t_in < mk <= t_out:
                    k = 3 if mk.tz_convert(NY).weekday() == TRIPLE.get(ins, 4) else 1
                    financing += k * NOTIONAL * weight * (-FIN_LONG[ins]) / 100 / 365  # long only in these strategies
        rows.append({"market": tr.market, "ins": ins, "side": side, "tag": tr.tag, "entry_time": t_in, "exit_time": t_out,
                     "entry": entry, "exit": exit_px, "reason": reason, "units": units, "q": q, "weight": weight,
                     "pts": pts, "bp": pts / entry * 1e4, "usd_gross": units * pts * q, "financing": financing,
                     "usd": units * pts * q - financing})
    return pd.DataFrame(rows)


def equity(name, df):
    """Daily mark-to-market equity at 17:00 New York (open trades at the last 1-minute bid close)."""
    marks = daily_marks(OOS0, OOS1 - pd.Timedelta(minutes=1))
    marks = marks[(marks >= OOS0) & (marks < OOS1)]
    eq = np.full(len(marks), START)
    mk_ns = marks.asi8
    for r in df.itertuples():
        M = m1(r.ins)
        close_i = np.searchsorted(mk_ns, r.exit_time.value, side="left")
        eq[close_i:] += r.usd
        open_m = np.flatnonzero((mk_ns > r.entry_time.value) & (mk_ns < r.exit_time.value))
        if len(open_m):
            j = np.searchsorted(M["t"], mk_ns[open_m], side="left") - 1
            px = M["bid_c"][j] if r.side > 0 else M["ask_c"][j]
            fin_so_far = np.arange(1, len(open_m) + 1) * (r.financing / max(1, len(open_m) + 1))
            eq[open_m] += r.units * r.side * (px - r.entry) * r.q - fin_so_far
    return pd.Series(eq, index=marks)


def stats(df, eq, years):
    peak = np.maximum.accumulate(eq.values)
    dd = peak - eq.values
    k = int(np.argmax(dd))
    rng = np.random.default_rng(7)
    boot = [rng.choice(df.bp.values, len(df)).mean() for _ in range(2000)] if len(df) else [np.nan]
    return {"trades": len(df), "net_pts": df.pts.mean(), "net_bp": df.bp.mean(),
            "bp_ci90": (float(np.percentile(boot, 5)), float(np.percentile(boot, 95))),
            "win": (df.usd > 0).mean(), "usd_total": df.usd.sum(), "usd_yr": df.usd.sum() / years,
            "pct_yr": df.usd.sum() / years / START * 100, "financing_total": df.financing.sum(),
            "max_dd_usd": float(dd.max()), "max_dd_pct_peak": float(dd[k] / peak[k] * 100),
            "max_dd_pct_start": float(dd.max() / START * 100), "stops": int((df.reason == "stop").sum())}


def by_year(df):
    g = df.groupby(df.exit_time.dt.year)
    return pd.DataFrame({"trades": g.size(), "net_bp": g.bp.mean(), "usd": g.usd.sum(),
                         "pct": g.usd.sum() / START * 100, "financing": g.financing.sum()})


def break_even(grid):
    """Spread multiple at which total USD crosses zero, linear between grid points; 0.0 if already <= 0 at 0x."""
    ks = sorted(grid)
    be = None
    for a, b in zip(ks, ks[1:]):
        if grid[a]["usd"] > 0 >= grid[b]["usd"]:
            be = a + (b - a) * grid[a]["usd"] / (grid[a]["usd"] - grid[b]["usd"])
            break
    return be if be is not None else (0.0 if grid[0]["usd"] <= 0 else f">{ks[-1]}")


def main():
    years = (OOS1 - OOS0).days / 365.25
    report = {}
    for name, cfg in STRATS.items():
        tpath = f"{ROOT}/results/{cfg['run']}/trades.csv"
        trades = pd.read_csv(tpath)
        sp = measure_spread(name, trades)
        spread = {k: v["fill_median"] for k, v in sp.items()}
        R = {"spreads": sp, "runs": {}}
        for delay in (0, 1, 5):
            for mode, fin in (("flat", True), ("actual", True), ("flat", False)):
                df = simulate(name, trades, delay, spread, mode, fin)
                eq = equity(name, df)
                key = f"d{delay}_{mode}_{'fin' if fin else 'nofin'}"
                st = stats(df, eq, years)
                st["by_year"] = by_year(df).reset_index().rename(columns={"exit_time": "year"}).to_dict("records")
                st["by_market"] = {m: {"trades": int(len(g)), "net_bp": float(g.bp.mean()), "net_pts": float(g.pts.mean()),
                                       "usd": float(g.usd.sum())} for m, g in df.groupby("ins")}
                R["runs"][key] = st
                if key == "d1_flat_fin":
                    df.to_csv(f"{OUT}/realistic_{name}_trades.csv", index=False)
                    eq.to_csv(f"{OUT}/realistic_{name}_equity.csv")
                print(name, key, f"n={st['trades']} bp={st['net_bp']:+.2f} pts={st['net_pts']:+.2f} "
                      f"%/yr={st['pct_yr']:+.2f} DD={st['max_dd_usd']:.0f} fin={st['financing_total']:.0f}", flush=True)
        # break-even flat cost (base: 1 min late, financing on). Net is linear in the flat spread except for the
        # few short stops, so solve on a grid of multiples of the measured spread.
        grid = {}
        for mult in (0, 0.5, 1, 2, 3, 5, 8, 12, 20):
            df = simulate(name, trades, 1, {k: v * mult for k, v in spread.items()}, "flat", True)
            grid[mult] = {"usd": float(df.usd.sum()), "net_bp": float(df.bp.mean()),
                          "by_ins": {i: float(g.usd.sum()) for i, g in df.groupby("ins")}}
        R["cost_grid"] = grid
        R["break_even_mult"] = break_even(grid)
        report[name] = R
    json.dump(report, open(f"{OUT}/realistic.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
