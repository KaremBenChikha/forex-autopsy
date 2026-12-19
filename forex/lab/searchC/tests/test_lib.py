"""Offline tests for searchC/lib.py: fills, stops, targets, limits, leverage, metrics, cache reader.
Synthetic M1 books: EUR_USD, bid 1.1000, ask 1.1002 (2 pip spread) unless a bar is overridden."""
import numpy as np
import pandas as pd
import pytest

import lib

P = 0.0001


def make_df(start="2024-01-09 14:00", n=90, bid=1.1000, spread=0.0002, over=None, drop=()):
    """M1 bars from `start` UTC (2024-01-09 14:00 UTC = 09:00 New York). over: {minute offset: {col: value}}."""
    t = pd.date_range(start, periods=n, freq="1min", tz="UTC")
    df = pd.DataFrame({"time": t})
    for k in "ohlc":
        df[f"bid_{k}"] = bid
        df[f"ask_{k}"] = bid + spread
    for off, cols in (over or {}).items():
        for c, v in cols.items():
            df.loc[off, c] = v
    return df.drop(index=list(drop)).reset_index(drop=True)


def ts(s):
    return pd.Timestamp(s, tz="UTC")


def trade(side=1, sig="2024-01-09 14:10", exit_="2024-01-09 14:30", stop=0.0100, **kw):
    return dict(side=side, t_sig=ts(sig), t_exit=ts(exit_), stop=stop, **kw)


def run(df, trades, delay=1):
    return lib.sim(lib.Book("EUR_USD", df), trades, delay=delay)


def test_pip_sizes():
    assert lib.pip("USD_JPY") == 0.01
    assert lib.pip("EUR_USD") == 0.0001


def test_market_long_fills_at_ask_of_next_bar_and_exits_at_bid():
    r = run(make_df(), [trade(side=1)]).iloc[0]
    assert r.filled and r.fill_i == 11               # signal 14:10 + 1 min delay -> bar 14:11 (offset 11)
    # buy at ask 1.1002, sell at bid 1.1000: -2 pips spread, -0.2 slippage
    assert r.pips == pytest.approx(-2.2)
    assert r.exit_kind == "time"
    assert r.gross == pytest.approx(0.0, abs=1e-9)     # at mid prices the round trip is flat
    assert r.cost == pytest.approx(2.2)


def test_market_short_sells_at_bid_buys_back_at_ask():
    r = run(make_df(), [trade(side=-1)]).iloc[0]
    assert r.pips == pytest.approx(-2.2)


def test_first_bar_at_least_delay_after_signal_when_bar_missing():
    # drop the 14:11 bar: the fill moves to the next available bar (14:12, offset index 11 after the drop)
    df = make_df(over={12: {"ask_o": 1.1010}}, drop=(11,))
    r = run(df, [trade(side=1)]).iloc[0]
    assert r.filled
    assert df.time.iloc[r.fill_i] == ts("2024-01-09 14:12")
    # entry at that bar's ask open 1.1010, exit at bid 1.1000: -10 pips - 0.2
    assert r.pips == pytest.approx(-10.2)


def test_stop_exits_at_stop_price_with_extra_half_pip():
    # long, 10 pip stop: stop price = ask 1.1002 - 0.0010 = 1.0992; bar 14:20 trades down to 1.0985, opens at 1.1000
    df = make_df(over={20: {"bid_l": 1.0985}})
    r = run(df, [trade(side=1, stop=0.0010)]).iloc[0]
    assert r.exit_kind == "stop"
    assert r.pips == pytest.approx(-10.0 - 0.2 - 0.5)


def test_gap_through_stop_fills_at_bar_open():
    df = make_df(over={20: {"bid_o": 1.0980, "bid_l": 1.0975}})
    r = run(df, [trade(side=1, stop=0.0010)]).iloc[0]
    assert r.exit_kind == "stop"
    assert r.pips == pytest.approx((1.0980 - 1.1002) / P - 0.2 - 0.5)   # -22.7


def test_target_only_fills_at_target_without_stop_extra():
    # long target +10 pips -> 1.1012; needs bid_h >= 1.1012 + 0.1 pip
    df = make_df(over={20: {"bid_h": 1.1015}})
    r = run(df, [trade(side=1, stop=0.0050, target=0.0010)]).iloc[0]
    assert r.exit_kind == "target"
    assert r.pips == pytest.approx(10.0 - 0.2)


def test_target_not_filled_if_only_touched_without_through():
    # bid_h exactly at the target is NOT enough (needs 0.1 pip through)
    df = make_df(over={20: {"bid_h": 1.1012}})
    r = run(df, [trade(side=1, stop=0.0050, target=0.0010)]).iloc[0]
    assert r.exit_kind == "time"


def test_stop_and_target_in_same_bar_counts_as_stop():
    df = make_df(over={20: {"bid_h": 1.1030, "bid_l": 1.0985}})
    r = run(df, [trade(side=1, stop=0.0010, target=0.0010)]).iloc[0]
    assert r.exit_kind == "stop"
    assert r.pips < 0


def test_unfilled_when_signal_after_data_or_entry_not_before_exit():
    df = make_df(n=30)                                           # data ends 14:29
    late = trade(sig="2024-01-09 15:00", exit_="2024-01-09 15:20")
    rev = trade(sig="2024-01-09 14:20", exit_="2024-01-09 14:20")  # entry bar index >= exit index
    out = run(df, [late, rev])
    assert not out.filled.any()
    assert out.pips.isna().all()


def test_buy_limit_fills_only_if_ask_trades_through_by_0p1_pip():
    L = 1.0995
    touch = make_df(over={15: {"ask_l": 1.0995}})                 # exactly at the limit: no fill
    thru = make_df(over={15: {"ask_l": 1.09948}})                 # more than 0.1 pip through (limit - 0.00001 = 1.09949)
    mk = lambda: trade(side=1, kind="lmt", limit=L, t_expire=ts("2024-01-09 14:25"), stop=0.0050)
    assert not run(touch, [mk()]).iloc[0].filled
    r = run(thru, [mk()]).iloc[0]
    assert r.filled and r.fill_i == 15
    assert r.pips == pytest.approx((1.1000 - L) / P - 0.2)       # fill at L, exit at bid 1.1000: +5 - 0.2


def test_leverage_is_capped_and_return_uses_it():
    df = make_df()
    tight = run(df, [trade(stop=0.0010)]).iloc[0]                 # 0.005*1.1002/0.001 = 5.5 -> cap 3.0
    wide = run(df, [trade(stop=0.0100)]).iloc[0]                  # 0.55
    assert tight.lev == 3.0
    assert wide.lev == pytest.approx(0.005 * 1.1002 / 0.0100)
    assert wide.ret == pytest.approx(wide.lev * wide.pips * P / 1.1002)


def test_exit_after_17h_new_york_closes_at_last_bar_of_the_fx_day():
    # 2024-01-09 21:00 UTC = 16:00 NY (EST). Bars run to 22:09 UTC; the 17:00 NY roll is at 22:00 UTC.
    df = make_df(start="2024-01-09 21:00", n=70)
    t = trade(sig="2024-01-09 21:10", exit_="2024-01-09 22:05", stop=0.0100)
    r = run(df, [t]).iloc[0]
    assert r.filled and r.exit_kind == "dayend"
    # exit at the close of the 21:59 bar (bid_c 1.1000): -2 spread -0.2 slip
    assert r.pips == pytest.approx(-2.2)


def test_add_local_fx_day_rolls_at_1700_new_york():
    df = pd.DataFrame({"time": pd.to_datetime(["2024-01-09 21:59", "2024-01-09 22:00"], utc=True)})
    out = lib.add_local(df)
    assert [str(d) for d in out.fxday] == ["2024-01-09", "2024-01-10"]
    assert out.ny.dt.hour.tolist() == [16, 17]


def test_metrics_small_sample_and_full_sample():
    assert lib.metrics(pd.DataFrame({"filled": [True] * 3}), "2024-01-01", "2025-01-01") == dict(n=3, orders=3)
    n = 6
    res = pd.DataFrame(dict(filled=[True] * n, ret=[0.01, -0.005, 0.02, 0.0, 0.01, -0.01], pips=[1.0] * n,
                            gross=[2.0] * n, cost=[1.0] * n, lev=[1.0] * n,
                            t_sig=pd.date_range("2024-01-10", periods=n, freq="30D", tz="UTC")))
    m = lib.metrics(res, "2024-01-01", "2025-01-01")
    assert m["n"] == 6 and m["fill"] == 1.0
    assert m["be_mult"] == pytest.approx(2.0)
    r = res.ret.values
    eq = np.cumprod(1 + r)
    assert m["maxdd"] == pytest.approx((1 - eq / np.maximum.accumulate(np.maximum(eq, 1))).max())
    assert m["t"] == pytest.approx(r.mean() / r.std(ddof=1) * np.sqrt(n))


def test_load_reads_month_files_and_filters_range(monkeypatch, tmp_path):
    monkeypatch.setattr(lib, "CACHE", str(tmp_path))
    d = tmp_path / "EUR_USD" / "M1"
    d.mkdir(parents=True)
    for month, day in (("2024-01", "2024-01-15"), ("2024-02", "2024-02-15"), ("2024-03", "2024-03-15")):
        pd.DataFrame({"time": pd.to_datetime([f"{day} 10:00", f"{day} 10:01"], utc=True), "bid_o": [1.0, 1.0]}
                     ).astype({"time": "datetime64[ns, UTC]"}).to_parquet(d / f"{month}.parquet")
    out = lib.load("EUR_USD", "M1", "2024-01-16", "2024-03-01")
    assert out.time.dt.strftime("%Y-%m-%d").unique().tolist() == ["2024-02-15"]
    assert len(out) == 2
