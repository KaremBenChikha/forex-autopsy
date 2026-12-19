"""Offline tests for bt.py: costs, next-day execution, metrics, signal dates. Synthetic CSVs live in tmp_path."""
import types
import numpy as np
import pandas as pd
import pytest

import bt


def make_data(tmp_path, monkeypatch, dates, closes, tbill=0.0, ff=0.0):
    """Write yf_SPY.csv, fred_DTB3.csv, fred_DFF.csv into tmp_path and return bt.Data(['SPY'])."""
    monkeypatch.setattr(bt, 'D', str(tmp_path))
    monkeypatch.setattr(bt, '_cache', {})
    idx = pd.DatetimeIndex(dates)
    pd.DataFrame({'Close': closes, 'Adj Close': closes}, index=idx).rename_axis('Date').to_csv(tmp_path / 'yf_SPY.csv')
    pd.DataFrame({'DTB3': tbill}, index=idx).rename_axis('DATE').to_csv(tmp_path / 'fred_DTB3.csv')
    pd.DataFrame({'DFF': ff}, index=idx).rename_axis('DATE').to_csv(tmp_path / 'fred_DFF.csv')
    return bt.Data(['SPY'])


def test_cash_rate_is_tbill_minus_half_point_floored_at_zero(tmp_path, monkeypatch):
    dates = ['2020-01-02', '2020-01-03']
    d = make_data(tmp_path, monkeypatch, dates, [100.0, 100.0], tbill=5.5)   # FRED quotes percent
    assert d.r_cash.iloc[0] == pytest.approx(0.05 / 252)
    assert d.r_bill.iloc[0] == pytest.approx(0.055 / 252)
    d = make_data(tmp_path, monkeypatch, dates, [100.0, 100.0], tbill=0.3)   # 0.3% - 0.5% < 0
    assert d.r_cash.iloc[0] == 0.0


def test_half_spread_tiers():
    ts = pd.Timestamp
    assert bt.half_spread('SPY', 100.0, ts('2020-06-01')) == pytest.approx(1e-4)      # liquid tier
    assert bt.half_spread('XYZ', 100.0, ts('2020-06-01')) == pytest.approx(2e-4)      # default tier
    assert bt.half_spread('TQQQ', 100.0, ts('2020-06-01')) == pytest.approx(3e-4)     # leveraged tier
    assert bt.half_spread('SPY', 100.0, ts('2005-06-01')) == pytest.approx(2e-4)      # doubled before 2010
    assert bt.half_spread('SPY', 10.0, ts('2020-06-01')) == pytest.approx(5e-4)       # 1 cent floor: 0.005/10


def test_ibkr_costs_and_next_close_execution(tmp_path, monkeypatch):
    # Signal dated day 0 (close 100) must trade at day 1 close (110), never at day 0 close.
    dates = ['2020-01-02', '2020-01-03', '2020-01-06']
    d = make_data(tmp_path, monkeypatch, dates, [100.0, 110.0, 121.0])
    W = pd.DataFrame({'SPY': [1.0]}, index=[pd.Timestamp(dates[0])])
    r = bt.run(d, W, dates[0], dates[-1], regime='IBKR')
    # start: IBKR FX cost = max(2, 10000*0.2e-4) = 2 -> cash 9998
    # day 1: floor(9998/110)=90 sh, trade value 9900, commission max(1, 0.45)=1,
    # half spread 1e-4 + slip 2e-4 on 9900 = 2.97 -> total order cost 3.97
    assert r['orders'] == 1
    assert r['traded'] == pytest.approx(9900.0)
    assert r['costs'] == pytest.approx(2.0 + 3.97)
    assert r['nav'].iloc[0] == pytest.approx(10000.0 - 2.0)          # nothing bought on signal day
    assert r['nav'].iloc[1] == pytest.approx(9998 - 9900 - 3.97 + 90 * 110)
    assert r['nav'].iloc[2] == pytest.approx(9998 - 9900 - 3.97 + 90 * 121)   # 10984.03


def test_wealthsimple_cad_charges_fx_on_every_trade(tmp_path, monkeypatch):
    dates = ['2020-01-02', '2020-01-03']
    d = make_data(tmp_path, monkeypatch, dates, [100.0, 100.0])
    W = pd.DataFrame({'SPY': [1.0]}, index=[pd.Timestamp(dates[0])])
    r = bt.run(d, W, dates[0], dates[-1], regime='WS_CAD')
    # 100 sh * 100 = 10000; 1.5% FX = 150; spread+slip 3e-4*10000 = 3 -> 153
    assert r['costs'] == pytest.approx(153.0)
    assert r['nav'].iloc[-1] == pytest.approx(10000 - 153.0)


def test_metrics_cagr_sharpe_maxdd(tmp_path, monkeypatch):
    # sharpe: returns 1% and 3%, zero bills: mean .02, std (ddof=1) sqrt(2)/100 -> sqrt(2)*sqrt(252)
    idx = pd.to_datetime(['2020-01-01', '2020-01-02', '2020-01-03'])
    data = types.SimpleNamespace(r_bill=pd.Series(0.0, idx))
    m = bt.metrics(dict(nav=pd.Series([10000.0, 10100.0, 10403.0], idx), costs=0.0, orders=0, traded=0.0), data)
    assert m['sharpe'] == pytest.approx(np.sqrt(504.0))
    # drawdown and CAGR: 366 days between first and last date
    idx = pd.to_datetime(['2020-01-01', '2020-06-01', '2020-09-01', '2021-01-01'])
    data = types.SimpleNamespace(r_bill=pd.Series(0.0, idx))
    nav = pd.Series([10000.0, 12000.0, 9000.0, 11000.0], idx)
    m = bt.metrics(dict(nav=nav, costs=0.0, orders=0, traded=0.0), data)
    assert m['maxdd'] == pytest.approx(-0.25)
    yrs = 366 / 365.25
    assert m['cagr'] == pytest.approx(1.1 ** (1 / yrs) - 1)


def test_rebal_dates_month_end_and_offset():
    idx = pd.bdate_range('2020-01-01', '2020-03-31')
    me = bt.rebal_dates(idx, 'M')
    assert list(me) == [pd.Timestamp('2020-01-31'), pd.Timestamp('2020-02-28'), pd.Timestamp('2020-03-31')]
    me2 = bt.rebal_dates(idx, 'M', offset=2)     # two trading days before the month end
    assert pd.Timestamp('2020-01-29') in me2 and pd.Timestamp('2020-02-26') in me2
    assert len(bt.rebal_dates(idx, 'D')) == len(idx)
