"""Offline tests of the bar building in build_data.py (no OANDA, no files)."""
import pandas as pd

import build_data as b


def candles(times_ny, vols=None):
    t = pd.DatetimeIndex(pd.to_datetime(times_ny)).tz_localize("America/New_York").tz_convert("UTC")
    n = len(t)
    return pd.DataFrame({"time": t, "volume": vols or [10] * n, "bid_o": range(n), "bid_h": [x + 2 for x in range(n)],
                         "bid_l": [x - 1 for x in range(n)], "bid_c": [x + 1 for x in range(n)]})


def test_m1_to_m5_aggregates_left_closed():
    idx = pd.date_range("2021-03-02 15:00", periods=10, freq="min", tz="UTC")
    m1 = pd.DataFrame({"time": idx, "volume": 1, "bid_o": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10.0],
                       "bid_h": [5, 3, 9, 4, 5, 6, 7, 20, 9, 10.0], "bid_l": [1, 2, 3, 0, 5, 6, 7, 8, 9, 2.0],
                       "bid_c": [2, 3, 4, 5, 6, 7, 8, 9, 10, 11.0]})
    out = b.m1_to_m5(m1)
    assert list(out.time) == [pd.Timestamp("2021-03-02 15:00", tz="UTC"), pd.Timestamp("2021-03-02 15:05", tz="UTC")]
    assert out.iloc[0].tolist()[1:] == [5, 1.0, 9.0, 0.0, 6.0]
    assert out.iloc[1].tolist()[1:] == [5, 6.0, 20.0, 2.0, 11.0]


def test_m5_weekend_rule_keeps_sunday_open_drops_friday_evening_and_saturday():
    d = candles(["2021-03-05 16:55", "2021-03-05 17:00", "2021-03-06 10:00", "2021-03-07 18:00", "2021-03-08 09:30"])
    got = b.bars_frame(d, "M5").time.tolist()
    # kept: Fri 16:55 NY = 21:55 UTC, Sun 18:00 NY = 23:00 UTC, Mon 09:30 NY = 14:30 UTC
    assert got == ["2021-03-05 21:55:00", "2021-03-07 23:00:00", "2021-03-08 14:30:00"]


def test_daily_rule_drops_saturday_only_zero_volume_and_duplicates():
    d = candles(["2021-03-04 17:00", "2021-03-04 17:00", "2021-03-05 17:00", "2021-03-06 17:00", "2021-03-07 17:00"],
                vols=[5, 5, 0, 7, 9])
    out = b.bars_frame(d, "D")
    assert out.time.tolist() == ["2021-03-04 22:00:00", "2021-03-07 22:00:00"]  # dup merged, vol 0 and Saturday gone
    assert list(out.columns) == ["time", "open", "high", "low", "close", "volume"]


def test_fx_close_date_is_next_calendar_day_of_17h_open():
    d = candles(["2021-03-04 17:00", "2021-03-05 17:00"])
    assert b.close_date(d).tolist() == ["2021-03-05", "2021-03-06"]


def test_qqq_stamp_is_17h_ny_of_previous_day_and_follows_dst():
    ts = [int(pd.Timestamp("2021-03-02 14:30", tz="UTC").timestamp()),   # EST session open
          int(pd.Timestamp("2021-03-16 13:30", tz="UTC").timestamp())]   # EDT session open
    st = b.qqq_stamp(ts)
    assert [x.strftime("%Y-%m-%d %H:%M") for x in st] == ["2021-03-01 22:00", "2021-03-15 21:00"]
