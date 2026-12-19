"""Offline tests for searchA/clock.py (generic clock trades on M1 bars) and gotobi.py (Tokyo 09:55 fix, S5 bars)."""
import datetime as dt

import numpy as np
import pandas as pd
import pytest

import clock
import gotobi
import lib

P = 0.0001


def m1(start, n, bid=1.1000, spread=0.0002, over=None):
    t = pd.date_range(start, periods=n, freq="1min", tz="UTC")
    df = pd.DataFrame(index=pd.Index(t, name="time"))
    for k in "ohlc":
        df[f"bid_{k}"], df[f"ask_{k}"] = bid, bid + spread
    for i, cols in (over or {}).items():
        for c, v in cols.items():
            df.iloc[i, df.columns.get_loc(c)] = v
    return df


def series(monkeypatch, df, ins="EUR_USD"):
    monkeypatch.setattr(clock, "load_m1", lambda *a, **k: df)
    return clock.Series(ins)


def test_local_ns_is_dst_aware():
    winter, summer = dt.date(2024, 1, 10), dt.date(2024, 7, 10)
    ny = clock.local_ns([winter, summer], (9, 0), "America/New_York")
    assert pd.Timestamp(ny[0], tz="UTC") == pd.Timestamp("2024-01-10 14:00", tz="UTC")
    assert pd.Timestamp(ny[1], tz="UTC") == pd.Timestamp("2024-07-10 13:00", tz="UTC")
    tk = clock.local_ns([winter], (9, 0), "Asia/Tokyo")                  # Japan has no DST: UTC+9
    assert pd.Timestamp(tk[0], tz="UTC") == pd.Timestamp("2024-01-10 00:00", tz="UTC")


def test_clock_trade_long_enters_at_ask_exits_at_bid_one_minute_late(monkeypatch):
    S = series(monkeypatch, m1("2024-01-10 09:00", 180, over={61: {"ask_o": 1.1004}, 91: {"bid_o": 1.1010, "ask_o": 1.1012}}))
    tr = clock.clock_trades(S, [dt.date(2024, 1, 10)], (10, 0), (10, 30), +1, "UTC", delay_min=1, stop_pips=50)
    r = tr.iloc[0]
    assert r.filled and r.reason == "time"
    # entry bar 10:01 ask_o 1.1004; exit bar 10:31 bid_o 1.1010: +6 pips -0.2 slip
    assert r.net_pips == pytest.approx(6.0 - 0.2)
    # spread in: (1.1004-1.1000)=4 pips, spread out: (1.1002-1.1010 -> bid 1.1010, ask 1.1012)=2 pips -> (4+2)/2 + 0.2
    assert r.cost_pips == pytest.approx(3.2)


def test_clock_trade_costs_and_gross_are_consistent(monkeypatch):
    S = series(monkeypatch, m1("2024-01-10 09:00", 180))
    r = clock.clock_trades(S, [dt.date(2024, 1, 10)], (10, 0), (10, 30), -1, "UTC", delay_min=0).iloc[0]
    # short: sell bid 1.1000, buy back ask 1.1002 -> -2 pips, -0.2 slip; spread 2 pips in and out -> cost = 2 + 0.2
    assert r.net_pips == pytest.approx(-2.2)
    assert r.cost_pips == pytest.approx(2.2)
    assert r.gross_pips == pytest.approx(0.0, abs=1e-9)
    assert r.mid_move == pytest.approx(0.0, abs=1e-9)


def test_clock_trade_stop_and_gap(monkeypatch):
    # long, 10 pip stop below ask 1.1002 -> 1.0992; bar at 10:10 (offset 70) trades to 1.0985
    S = series(monkeypatch, m1("2024-01-10 09:00", 180, over={70: {"bid_l": 1.0985}}))
    r = clock.clock_trades(S, [dt.date(2024, 1, 10)], (10, 0), (10, 30), +1, "UTC", delay_min=0, stop_pips=10).iloc[0]
    assert r.reason == "stop"
    assert r.net_pips == pytest.approx((1.0992 - 1.1002) / P - 0.2)        # -10.2
    S2 = series(monkeypatch, m1("2024-01-10 09:00", 180, over={70: {"bid_o": 1.0980, "bid_l": 1.0975}}))
    r2 = clock.clock_trades(S2, [dt.date(2024, 1, 10)], (10, 0), (10, 30), +1, "UTC", delay_min=0, stop_pips=10).iloc[0]
    assert r2.net_pips == pytest.approx((1.0980 - 1.1002) / P - 0.2)       # gap: fills at the open, -22.2


def test_clock_trade_skips_missing_data_and_zero_side(monkeypatch):
    df = m1("2024-01-10 09:00", 180)
    S = series(monkeypatch, df.drop(df.index[60:75]))                       # hole 10:00-10:14: gap > 3 minutes
    tr = clock.clock_trades(S, [dt.date(2024, 1, 10)], (10, 0), (10, 30), +1, "UTC", delay_min=0)
    assert not tr.iloc[0].filled
    S = series(monkeypatch, df)
    tr = clock.clock_trades(S, [dt.date(2024, 1, 10)], (10, 0), (10, 30), 0, "UTC", delay_min=0)
    assert not tr.iloc[0].filled


def test_clock_trade_b_next_day_and_per_date_sides(monkeypatch):
    df = m1("2024-01-10 09:00", 3 * 1440)
    S = series(monkeypatch, df)
    d = [dt.date(2024, 1, 10), dt.date(2024, 1, 11)]
    tr = clock.clock_trades(S, d, (22, 0), (8, 0), np.array([+1, -1]), "UTC", delay_min=0, b_next_day=True)
    assert tr.filled.tolist() == [True, True]
    assert tr.net_pips.tolist() == pytest.approx([-2.2, -2.2])


def test_limit_trade_fill_rule(monkeypatch):
    # sell limit at bid_o + 1 pip = 1.1001 placed at 10:00; needs bid_h >= 1.1001 + 0.1 pip
    over = {75: {"bid_h": 1.1005}}
    S = series(monkeypatch, m1("2024-01-10 09:00", 180, over=over))
    tr = clock.limit_trades(S, [dt.date(2024, 1, 10)], (10, 0), (10, 30), (11, 0), -1, "UTC", 1.0, delay_min=0)
    r = tr.iloc[0]
    assert r.filled
    # sold at 1.1001, bought back at ask 1.1002 at 11:00: -1 pip - 0.2 slip
    assert r.net_pips == pytest.approx(-1.2)
    S2 = series(monkeypatch, m1("2024-01-10 09:00", 180))
    miss = clock.limit_trades(S2, [dt.date(2024, 1, 10)], (10, 0), (10, 30), (11, 0), -1, "UTC", 1.0, delay_min=0).iloc[0]
    assert not miss.filled


def test_split_and_weekdays():
    tr = pd.DataFrame({"date": [dt.date(2010, 5, 5), dt.date(2022, 5, 5), dt.date(2025, 5, 5)], "x": [1, 2, 3]})
    assert clock.split(tr, "design").x.tolist() == [1]
    assert clock.split(tr, "valid").x.tolist() == [2]
    assert clock.split(tr, "hold").x.tolist() == [3]
    wd = clock.weekdays(2024, 2024)
    assert wd[0] == dt.date(2024, 1, 1) and len(wd) == 262 and all(d.weekday() < 5 for d in wd)


# ------------------------------------------------------------------ gotobi.py (Tokyo 09:55 fix, S5 bars)
def s5_day(bid=150.00, spread=0.02, date="2024-01-10"):
    t = pd.date_range(f"{date} 00:00", periods=1260, freq="5s", tz="UTC")  # 09:00-10:45 Tokyo
    df = pd.DataFrame({"time": t})
    for k in "ohlc":
        df[f"bid_{k}"], df[f"ask_{k}"] = bid, bid + spread
    return lib.Day(df, 5)


def test_tokyo_clock_to_ns():
    assert gotobi.T("2024-01-10", 9, 55) == pd.Timestamp("2024-01-10 00:55", tz="UTC").value
    assert gotobi.T("2024-01-10", 9, 55, 5) == pd.Timestamp("2024-01-10 00:55:05", tz="UTC").value


def test_short_fix_costs_spread_and_slippage():
    d = s5_day()
    r = gotobi.short_fix(d, "2024-01-10")
    assert r["filled"] and r["reason"] == "time"
    # short at bid 150.00, buy back at ask 150.02: -2 pips, -0.2 slip
    assert r["net_pips"] == pytest.approx(-2.2)
    assert r["cost_pips"] == pytest.approx(2.2)
    assert r["gross_pips"] == pytest.approx(0.0, abs=1e-9)
    assert r["stop_frac"] == pytest.approx(20 * 0.01 / 150.00)


def test_run_assembles_trade_table_and_skips_thin_days():
    days = {"2024-01-10": s5_day(), "2024-01-11": s5_day(date="2024-01-11")}
    tr = gotobi.run(gotobi.short_fix, days, [dt.date(2024, 1, 10), dt.date(2024, 1, 11), dt.date(2024, 1, 12)])
    assert len(tr) == 2                                   # 12 Jan has no data
    assert tr.filled.all() and tr.date.iloc[0] == dt.date(2024, 1, 10)
    split = gotobi.periods(tr)
    assert len(split["valid"]) == 0 and len(split["hold"]) == 2
