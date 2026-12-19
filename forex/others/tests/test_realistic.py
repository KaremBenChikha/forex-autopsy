"""Offline tests of the realistic engine on small synthetic 1-minute candles (hand-computed expectations)."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import realistic as r

SP = 1.0  # flat spread used in the tests


def make_m1(start, minutes, bid_o=130.0, spread=0.5, drop=()):
    """Synthetic M1: constant bid open/close, high = open + 0.1, low = open - 0.1, ask = bid + spread."""
    idx = pd.date_range(start, periods=minutes, freq="min", tz="UTC")
    idx = idx.delete(list(drop)) if drop else idx
    n = len(idx)
    bo = np.full(n, float(bid_o))
    return {"t": idx.as_unit("ns").asi8, "bid_o": bo, "bid_h": bo + 0.1, "bid_l": bo - 0.1, "bid_c": bo.copy(),
            "ask_o": bo + spread, "ask_h": bo + 0.1 + spread, "ask_l": bo - 0.1 + spread, "ask_c": bo + spread}


def trades(market="US500", side="long", entry="2021-03-02 15:00:00", exit_="2021-03-02 16:00:00", stop=np.nan,
           tag=3, reason="signal"):
    return pd.DataFrame([{"market": market, "side": side, "entry_time_utc": entry, "exit_time_utc": exit_,
                          "stop": stop, "tag": tag, "reason": reason}])


@pytest.fixture
def patch_m1(monkeypatch):
    def _set(M, ins="SPX500_USD"):
        monkeypatch.setattr(r, "_M1", {ins: M})
    return _set


def ramp_m1():
    """Opens climb 1 per minute from 100 at 14:30 UTC (minute 0), 300 minutes."""
    M = make_m1("2021-03-02 14:30", 300)
    M["bid_o"] = 100.0 + np.arange(len(M["t"]))
    M["bid_h"], M["bid_l"], M["bid_c"] = M["bid_o"] + 0.1, M["bid_o"] - 0.1, M["bid_o"].copy()
    return M


def test_fill_index_delay_and_gaps():
    M = make_m1("2021-03-02 15:00", 30, drop=[2, 3])  # quotes at 15:00, 15:01, then 15:04...
    t0 = pd.Timestamp("2021-03-02 15:00", tz="UTC").value
    minute = 60 * 10**9
    assert r.fill_index(M, t0, 0) == 0
    assert r.fill_index(M, t0 + 2 * minute, 0) == 2  # 15:02 missing -> first quote at or after is 15:04
    assert pd.Timestamp(M["t"][2], tz="UTC") == pd.Timestamp("2021-03-02 15:04", tz="UTC")
    assert r.fill_index(M, t0, 5) == 3  # 15:05 is the 4th remaining quote (15:00, 15:01, 15:04, 15:05)
    assert r.fill_index(M, t0 + 2 * minute, 1) == 3  # 15:04 + 1 min
    assert r.fill_index(M, t0 + 10_000 * minute, 0) is None
    assert r.fill_index(M, t0 + 28 * minute, 5) is None  # delayed fill falls off the end of the data


def test_long_pays_spread_at_entry_only(patch_m1):
    patch_m1(ramp_m1())
    df = r.simulate("gemini", trades(), 1, {"SPX500_USD": SP})
    t = df.iloc[0]
    assert t.entry == 131 + SP  # open of minute 15:01 is 131
    assert t.exit == 191  # open of 16:01, no spread charged on a long exit
    assert t.pts == 59.0 and t.reason == "strategy"
    assert t.bp == pytest.approx(59.0 / 132.0 * 1e4)
    assert t.units == pytest.approx(10_000 / 132.0)
    assert t.financing == 0.0  # no 17:00 NY crossed (22:00 UTC)


def test_short_pays_spread_at_exit_only(patch_m1):
    patch_m1(ramp_m1())
    df = r.simulate("gemini", trades(side="short"), 1, {"SPX500_USD": SP})
    t = df.iloc[0]
    assert t.entry == 131 and t.exit == 191 + SP
    assert t.pts == -(60.0 + SP)
    assert t.usd_gross == pytest.approx(t.units * t.pts)


def test_delay_zero_one_five_pick_different_minutes(patch_m1):
    patch_m1(ramp_m1())
    got = [r.simulate("gemini", trades(), d, {"SPX500_USD": 0.0}).iloc[0].entry for d in (0, 1, 5)]
    assert got == [130.0, 131.0, 135.0]


def test_long_stop_fills_at_stop_or_at_open_on_gap(patch_m1):
    M = make_m1("2021-03-02 14:30", 300)
    M["bid_o"][40], M["bid_l"][40] = 125.0, 119.0  # 15:10 trades through 120 from above: filled at the stop
    patch_m1(M)
    t = r.simulate("gemini", trades(stop=120.0), 1, {"SPX500_USD": SP}).iloc[0]
    assert t.reason == "stop" and t.exit == 120.0  # no spread on a long exit
    assert pd.Timestamp(t.exit_time) == pd.Timestamp("2021-03-02 15:10", tz="UTC")
    M["bid_o"][40], M["bid_l"][40] = 110.0, 108.0  # gaps open below the stop: filled at the open
    patch_m1(M)
    t = r.simulate("gemini", trades(stop=120.0), 1, {"SPX500_USD": SP}).iloc[0]
    assert t.reason == "stop" and t.exit == 110.0


def test_short_stop_uses_ask_side_and_gap(patch_m1):
    M = make_m1("2021-03-02 14:30", 300)
    M["bid_h"][40], M["bid_o"][40] = 134.5, 133.0  # ask high 135.5 >= 135; ask open 134 < stop -> fills at 135
    patch_m1(M)
    t = r.simulate("gemini", trades(side="short", stop=135.0), 1, {"SPX500_USD": SP}).iloc[0]
    assert t.reason == "stop" and t.exit == 135.0 and t.entry == 130.0  # short entry pays no spread
    assert t.pts == -5.0
    M["bid_o"][40], M["bid_h"][40] = 138.0, 138.5  # gap: ask open 139 beyond stop
    patch_m1(M)
    t = r.simulate("gemini", trades(side="short", stop=135.0), 1, {"SPX500_USD": SP}).iloc[0]
    assert t.exit == 139.0


def test_stop_not_hit_keeps_strategy_exit_and_stop_is_not_checked_on_exit_minute(patch_m1):
    M = make_m1("2021-03-02 14:30", 300)
    M["bid_l"][91] = 50.0  # exit minute 16:01 is index 91: slice(i, j_end) excludes it
    patch_m1(M)
    t = r.simulate("gemini", trades(stop=120.0), 1, {"SPX500_USD": 0.0}).iloc[0]
    assert t.reason == "strategy" and t.exit == 130.0


def test_grok_nominal_times_use_qqq_open_930_ny():
    tr = SimpleNamespace(entry_time_utc="2021-03-01 22:00:00", exit_time_utc=np.nan)  # bar stamped 17:00 EST day before
    e, x, kind = r.nominal_times("grok", tr)
    assert e == pd.Timestamp("2021-03-02 14:30", tz="UTC") and x is None and kind == "end"
    tr = SimpleNamespace(entry_time_utc="2021-03-14 21:00:00", exit_time_utc="2021-03-15 21:00:00")  # EDT from 03-14
    e, x, kind = r.nominal_times("grok", tr)
    assert e == pd.Timestamp("2021-03-15 13:30", tz="UTC")  # 9:30 EDT
    assert x == pd.Timestamp("2021-03-16 13:30", tz="UTC") and kind == "strategy"


def test_grok_units_scale_with_tag(patch_m1, monkeypatch):
    M = make_m1("2021-03-02 14:30", 120, bid_o=200.0)
    patch_m1(M, "NAS100_USD")
    monkeypatch.setattr(r, "OOS1", pd.Timestamp("2021-03-02 16:00", tz="UTC"))
    tr = trades(market="QQQ", entry="2021-03-01 22:00:00", exit_="2021-03-02 22:00:00", tag=2)
    tr["exit_time_utc"] = np.nan
    df = r.simulate("grok", tr, 0, {"NAS100_USD": 0.0})
    t = df.iloc[0]
    assert t.weight == pytest.approx(2 / 3) and t.reason == "end"
    assert t.units == pytest.approx(10_000 * (2 / 3) / 200.0)
    assert t.exit == 200.0 and t.exit_time == pd.Timestamp("2021-03-02 15:59", tz="UTC")


def test_financing_counts_17h_ny_crossings_triple_friday(patch_m1):
    # Thu 2021-03-04 15:00 UTC -> Mon 2021-03-08 15:00 UTC: crosses Thu (x1), Fri (x3); Sat/Sun have no mark
    patch_m1(make_m1("2021-03-04 14:30", 6000))
    tr = trades(entry="2021-03-04 15:00:00", exit_="2021-03-08 15:00:00")
    t = r.simulate("gemini", tr, 0, {"SPX500_USD": 0.0}).iloc[0]
    daily = 10_000 * 6.68 / 100 / 365
    assert t.financing == pytest.approx(4 * daily)
    assert t.usd == pytest.approx(t.usd_gross - 4 * daily)
    off = r.simulate("gemini", tr, 0, {"SPX500_USD": 0.0}, fin=False).iloc[0]
    assert off.financing == 0.0


def test_financing_gold_triples_wednesday_not_friday(patch_m1):
    patch_m1(make_m1("2021-03-02 14:30", 4000, bid_o=1700.0), "XAU_USD")
    # Tue 03-02 15:00 -> Thu 03-04 15:00: Tue (x1) + Wed (x3)
    t = r.simulate("gemini", trades(market="XAUUSD", entry="2021-03-02 15:00:00", exit_="2021-03-04 15:00:00"), 0,
                   {"XAU_USD": 0.0}).iloc[0]
    assert t.financing == pytest.approx(4 * 10_000 * 6.09 / 100 / 365)


def test_q_usd_uses_previous_ny_day_eur_rate(monkeypatch):
    monkeypatch.setattr(r, "EUR", pd.Series([1.10, 1.20], index=pd.to_datetime(["2021-03-01", "2021-03-02"])))
    ts = pd.Timestamp("2021-03-03 08:00", tz="UTC")  # NY date 03-03 -> rate of 03-02
    assert r.q_usd("DE30_EUR", ts) == 1.20
    assert r.q_usd("SPX500_USD", ts) == 1.0


def test_nominal_times_chatgpt_exit_and_gemini_stop_bar():
    ch = SimpleNamespace(entry_time_utc="2021-03-02 08:00:00", exit_time_utc=np.nan, market="DE40", reason="x")
    e, x, kind = r.nominal_times("chatgpt", ch)
    assert kind == "strategy" and x == pd.Timestamp("2021-03-02 10:30", tz="UTC")  # 09:00 Berlin (CET) + 150 min
    ge = SimpleNamespace(entry_time_utc="2021-03-02 08:00:00", exit_time_utc="2021-03-03 22:00:00", reason="stop")
    e, x, kind = r.nominal_times("gemini", ge)
    assert kind == "stop_bar" and x == pd.Timestamp("2021-03-04 22:00", tz="UTC")


def test_measure_spread_median_at_fill_minutes(patch_m1):
    M = make_m1("2021-03-02 14:30", 300)
    M["ask_o"][31] = M["bid_o"][31] + 2.0  # 15:01 entry minute spread 2.0, exit minute 16:01 stays 0.5
    M["ask_o"][91] = M["bid_o"][91] + 1.0
    patch_m1(M)
    r._M1.update({"JP225_USD": make_m1("2021-03-02 14:30", 300), "XAU_USD": make_m1("2021-03-02 14:30", 300)})
    tr = pd.concat([trades(), trades(market="JP225"), trades(market="XAUUSD")], ignore_index=True)
    sp = r.measure_spread("gemini", tr)["SPX500_USD"]
    assert sp["n"] == 2 and sp["fill_median"] == pytest.approx(1.5)


def test_stats_drawdown_ci_and_win():
    df = pd.DataFrame({"bp": [10.0, 10.0, 10.0, 10.0], "pts": [1.0] * 4, "usd": [5.0, 5.0, -2.0, 5.0],
                       "financing": [1.0] * 4, "reason": ["strategy", "stop", "stop", "strategy"]})
    eq = pd.Series([10_000.0, 10_100.0, 9_900.0, 10_200.0])
    s = r.stats(df, eq, years=2.0)
    assert s["bp_ci90"] == (10.0, 10.0) and s["net_bp"] == 10.0
    assert s["max_dd_usd"] == 200.0 and s["max_dd_pct_peak"] == pytest.approx(200 / 10_100 * 100)
    assert s["win"] == 0.75 and s["stops"] == 2 and s["usd_yr"] == 6.5 and s["financing_total"] == 4.0


def test_break_even_interpolation():
    g = {0: {"usd": 200.0}, 0.5: {"usd": 150.0}, 1: {"usd": 100.0}, 2: {"usd": -50.0}, 3: {"usd": -200.0}}
    assert r.break_even(g) == pytest.approx(1 + 1 * 100 / 150)
    assert r.break_even({0: {"usd": -5.0}, 1: {"usd": -9.0}}) == 0.0
    assert r.break_even({0: {"usd": 5.0}, 20: {"usd": 1.0}}) == ">20"
    assert r.break_even({0: {"usd": 5.0}, 1: {"usd": 0.0}}) == 1.0  # exact zero counts as crossed


def test_daily_marks_skip_weekends():
    m = r.daily_marks(pd.Timestamp("2021-03-04 15:00", tz="UTC"), pd.Timestamp("2021-03-08 15:00", tz="UTC"))
    assert [d.strftime("%a %H:%M") for d in m.tz_convert(r.NY)] == ["Thu 17:00", "Fri 17:00", "Mon 17:00", "Tue 17:00"]
