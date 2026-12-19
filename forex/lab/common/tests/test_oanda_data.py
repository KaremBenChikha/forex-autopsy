"""Offline tests for common/oanda_data.py: pure helpers plus fetch_range/load with `get` and `fetch_range` faked.
Nothing here reads the token file or touches the network."""
import os

import pandas as pd
import pytest

import oanda_data as od


def test_pip_size():
    assert od.pip_size("USD_JPY") == 0.01
    assert od.pip_size("EUR_JPY") == 0.01
    assert od.pip_size("EUR_USD") == 0.0001


def test_iso_formats_utc_and_converts_zone():
    assert od._iso(pd.Timestamp("2024-01-02 03:04:05", tz="UTC")) == "2024-01-02T03:04:05.000000000Z"
    ny = pd.Timestamp("2024-01-02 09:00", tz="America/New_York")  # = 14:00 UTC
    assert od._iso(ny) == "2024-01-02T14:00:00.000000000Z"
    assert od._iso(pd.Timestamp("2024-01-02 03:04:05.000001", tz="UTC")) == "2024-01-02T03:04:05.000001000Z"


def test_month_file_path(monkeypatch, tmp_path):
    monkeypatch.setattr(od, "CACHE", str(tmp_path))
    p = od._month_file("EUR_USD", "M1", pd.Period("2024-03", freq="M"))
    assert p == f"{tmp_path}/EUR_USD/M1/2024-03.parquet"


def _candle(t, complete=True, bid=1.0, ask=1.0002, volume=7):
    f = lambda x: {"o": str(x), "h": str(x + 0.0001), "l": str(x - 0.0001), "c": str(x)}
    return {"time": t, "complete": complete, "volume": volume, "bid": f(bid), "ask": f(ask)}


def test_fetch_range_parses_pages_and_drops_incomplete(monkeypatch):
    pages = [
        {"candles": [_candle("2024-01-02T00:00:00.000000000Z"),
                     _candle("2024-01-02T00:01:00.000000000Z", complete=False),
                     _candle("2024-01-02T00:02:00.000000000Z", bid=1.1, ask=1.1003)]},
        {"candles": []},
    ]
    calls = []

    def fake_get(path, **params):
        calls.append((path, params))
        return pages[len(calls) - 1]

    monkeypatch.setattr(od, "get", fake_get)
    df = od.fetch_range("EUR_USD", "M1", "2024-01-02", "2024-01-03")
    assert list(df.columns) == od.COLS
    assert len(df) == 2                                  # incomplete candle dropped
    assert df.volume.tolist() == [7, 7]
    assert df.bid_o.tolist() == [1.0, 1.1]
    assert df.ask_c.iloc[1] == pytest.approx(1.1003)
    assert str(df.time.dt.tz) == "UTC"
    assert calls[0][0] == "/v3/instruments/EUR_USD/candles"
    assert calls[0][1]["price"] == "BA" and calls[0][1]["granularity"] == "M1"
    assert calls[0][1]["from"] == "2024-01-02T00:00:00.000000000Z"
    # second page resumes just after the last candle received (+1 us, kept by _iso)
    assert len(calls) == 2
    assert calls[1][1]["from"] == "2024-01-02T00:02:00.000001000Z"


def test_fetch_range_excludes_candles_at_or_after_end(monkeypatch):
    page = {"candles": [_candle("2024-01-02T00:00:00.000000000Z"), _candle("2024-01-02T00:01:00.000000000Z"),
                        _candle("2024-01-02T00:02:00.000000000Z")]}
    monkeypatch.setattr(od, "get", lambda path, **p: page)
    df = od.fetch_range("EUR_USD", "M1", "2024-01-02 00:00", "2024-01-02 00:02")
    assert df.time.dt.strftime("%H:%M").tolist() == ["00:00", "00:01"]


def _fake_fetch_factory(calls):
    def fake(instrument, gran, start, end):
        calls.append((instrument, gran, pd.Timestamp(start), pd.Timestamp(end)))
        t = pd.Timestamp(start) + pd.Timedelta(hours=1)
        return pd.DataFrame({"time": [t], "volume": [1], "bid_o": [1.0], "bid_h": [1.0], "bid_l": [1.0], "bid_c": [1.0],
                             "ask_o": [1.0002], "ask_h": [1.0002], "ask_l": [1.0002], "ask_c": [1.0002]}
                            ).astype({"time": "datetime64[ns, UTC]"})
    return fake


def test_load_caches_past_months_and_computes_spread(monkeypatch, tmp_path):
    monkeypatch.setattr(od, "CACHE", str(tmp_path))
    calls = []
    monkeypatch.setattr(od, "fetch_range", _fake_fetch_factory(calls))
    out = od.load("EUR_USD", "M1", "2024-01-01", "2024-03-01", verbose=False)
    assert len(calls) == 3                                   # Jan, Feb, Mar (Mar is cut by `end` afterwards)
    assert [c[2].strftime("%Y-%m-%d") for c in calls] == ["2024-01-01", "2024-02-01", "2024-03-01"]
    assert len(out) == 2                                     # the March row (01:00) is >= end
    assert out.spread_pips.tolist() == pytest.approx([2.0, 2.0])
    assert os.path.exists(f"{tmp_path}/EUR_USD/M1/2024-01.parquet")

    calls.clear()
    again = od.load("EUR_USD", "M1", "2024-01-01", "2024-03-01", verbose=False)
    assert calls == []                                       # all served from parquet cache
    assert again.time.tolist() == out.time.tolist()

    od.load("EUR_USD", "M1", "2024-01-01", "2024-03-01", refresh=True, verbose=False)
    assert len(calls) == 3                                   # refresh forces a re-fetch


def test_load_jpy_spread_uses_jpy_pip(monkeypatch, tmp_path):
    monkeypatch.setattr(od, "CACHE", str(tmp_path))

    def fake(instrument, gran, start, end):
        t = pd.Timestamp(start) + pd.Timedelta(hours=1)
        return pd.DataFrame({"time": [t], "volume": [1], "bid_o": [150.0], "bid_h": [150.0], "bid_l": [150.0],
                             "bid_c": [150.00], "ask_o": [150.02], "ask_h": [150.02], "ask_l": [150.02],
                             "ask_c": [150.02]}).astype({"time": "datetime64[ns, UTC]"})

    monkeypatch.setattr(od, "fetch_range", fake)
    out = od.load("USD_JPY", "M1", "2024-01-01", "2024-01-31", verbose=False)
    assert out.spread_pips.iloc[0] == pytest.approx(2.0)


def test_fetch_range_paging_writes_no_duplicate_candles(monkeypatch):
    """Regression: OANDA returns candles at or after `from` (inclusive). Before the fix, `from` lost its +1 us, so every
    page started with the previous page's last candle and one duplicate row was written per page."""
    times = pd.date_range("2024-01-02", periods=12, freq="1min", tz="UTC")
    served = []

    def fake_get(path, **params):
        frm = pd.Timestamp(params["from"].replace("000Z", "Z"))
        page = [t for t in times if t >= frm][:5]          # inclusive `from`, small pages
        served.extend(page)
        return {"candles": [_candle(t.strftime("%Y-%m-%dT%H:%M:%S.000000000Z")) for t in page]}

    monkeypatch.setattr(od, "get", fake_get)
    df = od.fetch_range("EUR_USD", "M1", "2024-01-02", "2024-01-03")
    assert len(df) == 12
    assert df.time.is_unique
    assert len(served) == 12                               # no candle requested twice (the _iso fix)


def test_load_drops_duplicates_already_in_an_old_cache(monkeypatch, tmp_path):
    monkeypatch.setattr(od, "CACHE", str(tmp_path))
    t = pd.to_datetime(["2024-01-02 00:00", "2024-01-02 00:01", "2024-01-02 00:01", "2024-01-02 00:02"], utc=True)
    df = pd.DataFrame({"time": t.astype("datetime64[ns, UTC]"), "volume": 1,
                       **{c: 1.0 for c in od.COLS if c not in ("time", "volume")}})
    os.makedirs(tmp_path / "EUR_USD" / "M1")
    df.to_parquet(tmp_path / "EUR_USD" / "M1" / "2024-01.parquet", index=False)
    monkeypatch.setattr(od, "fetch_range", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no fetch")))
    out = od.load("EUR_USD", "M1", "2024-01-02", "2024-01-03", verbose=False)
    assert len(out) == 3 and out.time.is_unique
