"""Offline tests for searchA/lib.py: Tokyo calendar, gotobi days, fill engine, statistics, trial log."""
import datetime as dt
import math

import numpy as np
import pandas as pd
import pytest

import lib

D = dt.date


def test_pip():
    assert lib.pip("USD_JPY") == 0.01 and lib.pip("EUR_USD") == 0.0001


def test_tokyo_business_weekends_holidays_and_new_year():
    assert lib.tokyo_business(D(2024, 6, 5))            # Wednesday
    assert not lib.tokyo_business(D(2024, 6, 8))        # Saturday
    assert not lib.tokyo_business(D(2024, 6, 9))        # Sunday
    assert not lib.tokyo_business(D(2024, 4, 29))       # Showa Day (public holiday)
    assert not lib.tokyo_business(D(2024, 12, 31))      # bank closure
    assert not lib.tokyo_business(D(2024, 1, 2)) and not lib.tokyo_business(D(2024, 1, 3))
    assert lib.tokyo_business(D(2024, 1, 4))


def test_gotobi_plain_weekday_and_all_months_have_six_days():
    g = lib.gotobi_days(2024, 2024)
    assert D(2024, 6, 5) in g and D(2024, 9, 10) in g and D(2024, 7, 25) in g
    # every month contributes six settlement dates (some may coincide after shifting, so >= 5 per month, <= 6)
    for m in range(1, 13):
        n = sum(1 for d in g if d.month == m and d.year == 2024)
        assert 5 <= n <= 6


def test_gotobi_weekend_moves_to_prior_business_day():
    g = lib.gotobi_days(2024, 2024)
    # 2024-06-15 is Saturday -> Friday 06-14; 2024-06-30 is Sunday -> Friday 06-28
    assert D(2024, 6, 15) not in g and D(2024, 6, 14) in g
    assert D(2024, 6, 30) not in g and D(2024, 6, 28) in g
    # 2024-02-25 is Sunday; Friday 02-23 is the Emperor's Birthday holiday, so it lands on Thursday 02-22
    assert D(2024, 2, 25) not in g and D(2024, 2, 23) not in g and D(2024, 2, 22) in g


def test_gotobi_end_of_february_replaces_the_30th():
    leap = lib.gotobi_days(2024, 2024)
    assert D(2024, 2, 29) in leap                      # leap year: last day (Thursday)
    common = lib.gotobi_days(2023, 2023)
    assert D(2023, 2, 28) in common                    # 28 Feb 2023 is a Tuesday
    assert not any(d.month == 2 and d.day >= 29 for d in common)


def test_gotobi_holiday_cascade_golden_week_2024():
    g = lib.gotobi_days(2024, 2024)
    # 5 May 2024 is Sunday; 4 May Sat, 3 May holiday, so the settlement lands on Thursday 2 May
    assert D(2024, 5, 2) in g
    assert not ({D(2024, 5, 3), D(2024, 5, 4), D(2024, 5, 5)} & g)


def test_gotobi_new_year_skips_back_into_previous_year():
    # 5 Jan 2025 is Sunday; walking back hits 4 Jan (Sat), 3 Jan, 2 Jan, 1 Jan (closed), 31 Dec (closed) -> 30 Dec 2024
    g = lib.gotobi_days(2025, 2025)
    assert D(2024, 12, 30) in g
    assert D(2025, 1, 5) not in g and D(2025, 1, 3) not in g


def test_day_idx_and_market_fill_use_ask_for_buys_and_bid_for_sells():
    t = pd.date_range("2024-01-10 00:00", periods=5, freq="5s", tz="UTC")
    df = pd.DataFrame({"time": t})
    for i, k in enumerate(["bid_o", "bid_h", "bid_l", "bid_c", "ask_o", "ask_h", "ask_l", "ask_c"]):
        df[k] = 150.0 + (0.02 if k.startswith("ask") else 0.0)
    df.loc[2, "bid_o"], df.loc[2, "ask_o"] = 150.10, 150.12
    d = lib.Day(df, 5)
    assert d.idx(lib.ns(t[1]) + 1) == 2                # first bar starting at or after ts
    assert d.idx(lib.ns(t[2])) == 2                    # exact start counts
    assert lib.market(d, lib.ns(t[1]) + 1, +1) == (2, 150.12)
    assert lib.market(d, lib.ns(t[1]) + 1, -1) == (2, 150.10)
    assert lib.market(d, lib.ns(t[4]) + 1, +1) == (None, None)   # no bar left


def _flat_day(n=20, bid=150.00, ask=150.02, over=None):
    t = pd.date_range("2024-01-10 00:00", periods=n, freq="1min", tz="UTC")
    df = pd.DataFrame({"time": t})
    for k in ("o", "h", "l", "c"):
        df[f"bid_{k}"], df[f"ask_{k}"] = bid, ask
    for i, cols in (over or {}).items():
        for c, v in cols.items():
            df.loc[i, c] = v
    return lib.Day(df, 60), t


def test_hold_stop_time_exit_and_nodata():
    d, t = _flat_day(over={5: {"bid_l": 149.70}})
    exit_ns = lib.ns(t[10])
    # long from bar 1 at 150.02, stop 149.80: bar 5 trades to 149.70 -> exits at min(bid_o=150.00, stop 149.80)=149.80
    assert lib.hold(d, 1, 150.02, +1, 149.80, exit_ns, 0) == (149.80, "stop")
    # no stop touched: market exit at the bid open of the exit bar
    d2, t2 = _flat_day()
    assert lib.hold(d2, 1, 150.02, +1, 149.00, lib.ns(t2[10]), 0) == (150.00, "time")
    # short: stop above, exit at ask
    assert lib.hold(d2, 1, 150.00, -1, 151.00, lib.ns(t2[10]), 0) == (150.02, "time")
    # exit time beyond the data
    assert lib.hold(d2, 1, 150.02, +1, 149.00, lib.ns(t2[19]) + 10**12, 0) == (None, "nodata")


def test_hold_take_profit_needs_through_by_threshold():
    d, t = _flat_day(over={4: {"bid_h": 150.50}})
    # long target 150.40: bid_h 150.50 >= 150.40 + 0.1 pip (0.001) -> take profit at max(bid_o, tp)=150.40
    assert lib.hold(d, 1, 150.02, +1, 149.0, lib.ns(t[10]), 0, tp_px=150.40, p=0.01) == (150.40, "tp")


def test_limit_fill_requires_opposite_quote_through_by_0p1_pip():
    d, t = _flat_day(over={6: {"bid_h": 150.30}})
    # sell limit at 150.29: needs bid_h >= 150.29 + 0.001 = 150.291 -> bar 6 fills
    assert lib.limit_fill(d, lib.ns(t[2]), lib.ns(t[10]), -1, 150.29, 0.01) == (6, 150.29)
    # limit at 150.30 exactly touched is not enough (needs 150.301)
    assert lib.limit_fill(d, lib.ns(t[2]), lib.ns(t[10]), -1, 150.30, 0.01) == (None, None)
    # window ending before bar 6
    assert lib.limit_fill(d, lib.ns(t[2]), lib.ns(t[6]), -1, 150.29, 0.01) == (None, None)


def test_normal_cdf_inverse_and_tstat():
    assert lib.ncdf(0) == pytest.approx(0.5)
    assert lib.ncdf(1.96) == pytest.approx(0.975, abs=1e-4)
    assert lib.ninv(0.975) == pytest.approx(1.959964, abs=1e-5)
    assert lib.tstat([1, 2, 3]) == pytest.approx(2 / (1 / math.sqrt(3)))   # mean 2, sd 1, n 3
    assert math.isnan(lib.tstat([1, 1, 1])) and math.isnan(lib.tstat([1, 2]))


def test_haircut_t_bonferroni():
    assert lib.haircut_t(2.5, 1) == pytest.approx(2.5, abs=1e-4)           # one trial: unchanged
    h = lib.haircut_t(2.5, 5)                                              # p = 0.0124 * 5 = 0.0621 -> z about 1.87
    assert 1.8 < h < 1.95
    assert lib.haircut_t(2.0, 100) == 0.0                                  # adjusted p saturates at 1
    assert lib.haircut_t(-2.5, 5) == pytest.approx(-h)
    assert math.isnan(lib.haircut_t(float("nan"), 3))


def _trades(net):
    n = len(net)
    return pd.DataFrame({"date": pd.date_range("2022-01-03", periods=n, freq="30D").date, "net_pips": net,
                         "gross_pips": [x + 1.0 for x in net], "cost_pips": [1.0] * n, "ret": [x * 1e-4 / 100 for x in net],
                         "stop_frac": [0.002] * n, "filled": [True] * n})


def test_summarize_hand_computed_metrics():
    tr = _trades([2.0, -1.0, 3.0, 0.0])
    m = lib.summarize(tr)
    assert m["signals"] == 4 and m["trades"] == 4
    assert m["net_pips"] == pytest.approx(1.0) and m["gross_pips"] == pytest.approx(2.0)
    assert m["win"] == pytest.approx(0.5)
    assert m["breakeven_ratio"] == pytest.approx(2.0)
    assert m["lev"] == pytest.approx(min(3.0, 0.005 / 0.002))               # 2.5x
    assert m["t"] == pytest.approx(lib.tstat([2.0, -1.0, 3.0, 0.0]))
    # unfilled signals count as signals but not trades; < 3 trades returns the short dict
    tr2 = pd.concat([tr.head(2), _trades([1.0]).assign(filled=False)], ignore_index=True)
    assert lib.summarize(tr2) == {"signals": 3, "trades": 2}


def test_trial_log_and_count(monkeypatch, tmp_path):
    f = tmp_path / "trials.csv"
    monkeypatch.setattr(lib, "TRIALS", str(f))
    assert lib.ntrials() == 0
    m = lib.summarize(_trades([2.0, -1.0, 3.0, 0.0, 1.0]))
    lib.log_trial("ideaX", "p=1", "design", m)
    lib.log_trial("ideaY", "p=2", "valid", {"trades": 1})
    assert lib.ntrials() == 2
    rows = f.read_text().splitlines()
    assert rows[0].startswith("date,idea,params")
    assert ",ideaX,p=1,design,5,1.000," in rows[1]          # trades=5, mean net pips = 1.000
