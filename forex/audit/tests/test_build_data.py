"""Offline tests of build_data.py on small synthetic bars (no market data needed)."""
import io
import lzma
import struct
import zipfile

import numpy as np
import pandas as pd
import pytest

import build_data as bd


def _ts(s):
    return pd.Timestamp(s)


def test_drop_weekend_new_york_rule_summer_and_winter():
    # Summer (EDT = UTC-4): Fri 17:00 NY = 21:00 UTC, Sun 17:00 NY = 21:00 UTC.
    idx = pd.DatetimeIndex(["2024-07-05 20:55",   # Fri 16:55 NY  keep
                            "2024-07-05 21:00",   # Fri 17:00 NY  drop
                            "2024-07-06 12:00",   # Saturday      drop
                            "2024-07-07 20:55",   # Sun 16:55 NY  drop
                            "2024-07-07 21:00"])  # Sun 17:00 NY  keep
    df = pd.DataFrame({"x": range(5)}, index=idx)
    assert list(bd.drop_weekend(df).x) == [0, 4]
    # Winter (EST = UTC-5): the boundary moves to 22:00 UTC.
    idx = pd.DatetimeIndex(["2024-01-05 21:55", "2024-01-05 22:00", "2024-01-07 21:55", "2024-01-07 22:00"])
    df = pd.DataFrame({"x": range(4)}, index=idx)
    assert list(bd.drop_weekend(df).x) == [0, 3]


def test_to_m5_aggregation_and_gaps():
    idx = pd.to_datetime(["2024-01-02 10:00", "2024-01-02 10:01", "2024-01-02 10:04",
                          "2024-01-02 10:05", "2024-01-02 10:06",
                          "2024-01-02 10:15"])           # 10:10 bucket is empty
    m1 = pd.DataFrame({"open": [1.0, 1.1, 1.3, 2.0, 2.2, 3.0],
                       "high": [1.2, 1.5, 1.4, 2.5, 2.3, 3.1],
                       "low": [0.9, 1.0, 1.2, 1.9, 2.0, 2.9],
                       "close": [1.1, 1.4, 1.35, 2.2, 2.1, 3.05],
                       "volume": [1, 2, 3, 4, 5, 6]}, index=idx)
    m5 = bd.to_m5(m1)
    assert list(m5.index) == [_ts("2024-01-02 10:00"), _ts("2024-01-02 10:05"), _ts("2024-01-02 10:15")]
    a = m5.iloc[0]
    assert (a.open, a.high, a.low, a.close, a.volume) == (1.0, 1.5, 0.9, 1.35, 6)
    b = m5.iloc[1]
    assert (b.open, b.high, b.low, b.close, b.volume) == (2.0, 2.5, 1.9, 2.1, 9)


def test_fx_daily_uses_last_bar_closing_at_or_before_1700_ny():
    # Summer: 17:00 NY = 21:00 UTC. The bar opening 20:55 UTC closes at 17:00 NY and is the day's value.
    # The bar opening 21:00 UTC belongs to the next NY trading date.
    idx = pd.to_datetime(["2024-07-09 20:50", "2024-07-09 20:55", "2024-07-09 21:00", "2024-07-10 20:55"])
    eur = pd.DataFrame({"close": [1.08, 1.10, 1.50, 1.20]}, index=idx)
    jpy = pd.DataFrame({"close": [150.0, 160.0, 999.0, 200.0]}, index=idx)
    fx = bd.fx_daily(eur, jpy)
    assert fx.index.name == "date"
    d1, d2 = pd.Timestamp("2024-07-09").date(), pd.Timestamp("2024-07-10").date()
    assert fx.loc[d1, "EUR"] == pytest.approx(1.10)
    assert fx.loc[d1, "JPY"] == pytest.approx(1 / 160.0)
    # The 21:00 UTC bar of the 9th closes at 17:05 NY, so it belongs to the 10th; the 10th's own 20:55 bar is later
    # and wins (last close of that date).
    assert fx.loc[d2, "EUR"] == pytest.approx(1.20)
    assert fx.loc[d2, "JPY"] == pytest.approx(1 / 200.0)


def _histdata_zip(path, rows):
    text = "\n".join(f"{t.strftime('%Y%m%d %H%M%S')};{o};{o};{o};{o};0" for t, o in rows)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("DAT_MT_EURUSD_M1_2024.csv", text)


def _setup_histdata(tmp_path, monkeypatch, rows):
    (tmp_path / "raw" / "histdata").mkdir(parents=True)
    _histdata_zip(tmp_path / "raw" / "histdata" / "EURUSD_2024.zip", rows)
    monkeypatch.setattr(bd, "ROOT", str(tmp_path))


def test_m1_histdata_offset_follows_new_york_clock_each_week(tmp_path, monkeypatch):
    # Raw clock moves with summer time: the first bar of a week is Sunday 17:00 raw in both seasons.
    # Winter week (Jan): New York is UTC-5 -> +5h. Summer week (Jul): UTC-4 -> +4h.
    rows = [(_ts("2024-01-07 17:00"), 1.0), (_ts("2024-01-07 17:01"), 1.1), (_ts("2024-01-08 09:00"), 1.2),
            (_ts("2024-07-07 17:00"), 2.0), (_ts("2024-07-07 17:01"), 2.1)]
    _setup_histdata(tmp_path, monkeypatch, rows)
    m1 = bd.m1_histdata("EURUSD")
    assert list(m1.index) == [_ts("2024-01-07 22:00"), _ts("2024-01-07 22:01"), _ts("2024-01-08 14:00"),
                              _ts("2024-07-07 21:00"), _ts("2024-07-07 21:01")]
    assert list(m1.open) == [1.0, 1.1, 1.2, 2.0, 2.1]


def test_m1_histdata_week_without_sunday_open_takes_neighbour_offset(tmp_path, monkeypatch):
    # Second week starts on a Monday (holiday gap): it borrows the previous week's offset (+5h), not a bogus 22h.
    rows = [(_ts("2024-01-07 17:00"), 1.0), (_ts("2024-01-07 17:01"), 1.1),
            (_ts("2024-01-15 00:00"), 5.0), (_ts("2024-01-15 00:01"), 5.1)]
    _setup_histdata(tmp_path, monkeypatch, rows)
    m1 = bd.m1_histdata("EURUSD")
    assert list(m1.index[2:]) == [_ts("2024-01-15 05:00"), _ts("2024-01-15 05:01")]


def test_m1_histdata_drops_duplicate_minutes(tmp_path, monkeypatch):
    rows = [(_ts("2024-01-07 17:00"), 1.0), (_ts("2024-01-07 17:00"), 9.9), (_ts("2024-01-07 17:01"), 1.1)]
    _setup_histdata(tmp_path, monkeypatch, rows)
    assert len(bd.m1_histdata("EURUSD")) == 2


def test_m1_dukascopy_decodes_bi5_and_drops_zero_volume_minutes(tmp_path, monkeypatch):
    # record: seconds since midnight, open, close, low, high (points), volume (float32), big-endian
    recs = [(60, 108000, 108020, 107990, 108050, 1.5),
            (120, 108020, 108020, 108020, 108020, 0.0),      # flat, tick-less filler minute
            (180, 108030, 108010, 108000, 108040, 2.0)]
    blob = b"".join(struct.pack(">iiiiif", *r) for r in recs)
    d = tmp_path / "raw" / "EURUSD"
    d.mkdir(parents=True)
    (d / "2024-01-02.bi5").write_bytes(lzma.compress(blob))
    (d / "2024-01-03.bi5").write_bytes(b"")                  # empty day is skipped
    monkeypatch.setattr(bd, "ROOT", str(tmp_path))
    m1 = bd.m1_dukascopy("EURUSD")
    assert list(m1.index) == [_ts("2024-01-02 00:01:00"), _ts("2024-01-02 00:03:00")]
    r = m1.iloc[0]
    assert (r.open, r.close, r.low, r.high) == pytest.approx((1.08000, 1.08020, 1.07990, 1.08050))
    assert list(m1.volume) == [1.5, 2.0]


def test_main_histdata_end_to_end_writes_m5_and_fx_daily(tmp_path, monkeypatch):
    (tmp_path / "raw" / "histdata").mkdir(parents=True)
    (tmp_path / "repo" / "data").mkdir(parents=True)
    (tmp_path / "repo" / "data" / "markets.csv").write_text("pair,spread\n")
    # Monday 2024-01-08, raw clock = New York clock; 16:55 raw = 21:55 UTC = last bar before 17:00 NY close.
    mins = pd.date_range("2024-01-07 17:00", "2024-01-08 17:09", freq="min")
    for pair, base in (("EURUSD", 1.1), ("USDJPY", 150.0)):
        text = "\n".join(f"{t.strftime('%Y%m%d %H%M%S')};{base};{base};{base};{base};0" for t in mins)
        with zipfile.ZipFile(tmp_path / "raw" / "histdata" / f"{pair}_2024.zip", "w") as z:
            z.writestr("x.csv", text)
    monkeypatch.setattr(bd, "ROOT", str(tmp_path))
    bd.main("histdata")
    out = tmp_path / "data_histdata"
    m5 = pd.read_csv(out / "EURUSD_M5.csv")
    assert list(m5.columns) == ["time", "open", "high", "low", "close", "volume"]
    assert m5.time.iloc[0] == "2024-01-07 22:00:00"          # Sunday 17:00 NY
    assert m5.time.iloc[-1] == "2024-01-08 22:05:00"
    fx = pd.read_csv(out / "fx_daily.csv")
    assert fx.EUR.iloc[0] == pytest.approx(1.1)
    assert fx.JPY.iloc[0] == pytest.approx(1 / 150.0)
    assert (out / "markets.csv").exists()
