"""Offline tests for lab.py: commissions, half spreads, signal timing helpers, simulate(), metrics, rule_pass."""
import numpy as np
import pandas as pd
import pytest

import lab


def write_px(tmp_path, ticker, dates, opens, closes, divs=None):
    idx = pd.DatetimeIndex(dates)
    df = pd.DataFrame({'Open': opens, 'High': np.maximum(opens, closes), 'Low': np.minimum(opens, closes),
                       'Close': closes, 'Adj Close': closes, 'Dividends': divs if divs is not None else 0.0}, index=idx)
    df.rename_axis('Date').to_csv(tmp_path / ('yf_%s.csv' % ticker))
    pd.DataFrame({'DTB3': 0.0}, index=idx).rename_axis('DATE').to_csv(tmp_path / 'fred_DTB3.csv')


@pytest.fixture
def datadir(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, 'DATA', str(tmp_path))
    monkeypatch.setattr(lab, '_cache', {})
    return tmp_path


def test_ibkr_commission_min_max_and_per_share():
    c = lab.REGIMES['ibkr']['comm']
    assert c(100, 5000) == pytest.approx(1.0)       # 0.5 -> min USD 1
    assert c(1000, 50000) == pytest.approx(5.0)     # 0.005/share
    assert c(1000, 300) == pytest.approx(3.0)       # capped at 1% of value
    assert c(10, 5) == pytest.approx(0.05)          # 1% cap beats the USD 1 minimum
    assert lab.REGIMES['ws_cad']['pct'] == 0.015 and lab.REGIMES['ws_usd']['comm'](100, 5000) == 0.0


def test_half_spread_schedule():
    ts = pd.Timestamp
    assert lab.half_spread('SPY', ts('1996-01-02')) == 0.0625
    assert lab.half_spread('SPY', ts('2000-01-03')) == 0.03125
    assert lab.half_spread('SPY', ts('2003-01-02')) == 0.01      # floor of 1 cent
    assert lab.half_spread('SPY', ts('2010-01-04')) == 0.005
    assert lab.half_spread('MTUM', ts('2015-01-02')) == 0.03
    assert lab.half_spread('VBMFX', ts('1996-01-02')) == 0.0


def test_signal_helpers_execute_after_the_signal():
    sig = pd.Series([0, 1, 1, 0])
    no = lab.signal_next_open('X', sig)                      # signal on close t -> order at open t+1
    assert list(no.w_id) == [0, 0, 1, 1] and list(no.w_on) == [0, 0, 1, 1]
    nc = lab.signal_next_close('X', sig)                     # one full day of delay: close of t+1
    assert list(nc.w_on) == [0, 0, 1, 1] and list(nc.w_id) == [0, 0, 0, 1]
    sc = lab.signal_same_close('X', sig)                     # MOC approximation: same close
    assert list(sc.w_on) == [0, 1, 1, 0] and list(sc.w_id) == [0, 0, 1, 1]
    hc = lab.hold_close_to_close('X', pd.Series([False, True, True, False]))
    assert list(hc.w_id) == [0, 1, 1, 0] and list(hc.w_on) == [1, 1, 0, 0]
    assert list(lab.signal_next_open('X', sig, lev=1.5).w_id) == [0, 0, 1.5, 1.5]


def test_simulate_buy_and_hold_ibkr(datadir):
    dates = ['2020-01-02', '2020-01-03', '2020-01-06']
    write_px(datadir, 'SPY', dates, [100.0, 105.0, 110.0], [100.0, 110.0, 120.0])
    w = {'SPY': pd.DataFrame({'w_id': 1.0, 'w_on': 1.0}, index=pd.DatetimeIndex(dates))}
    r = lab.simulate(w, pd.Timestamp('2020-01-01'), pd.Timestamp('2020-12-31'), 'ibkr', start_usd=7050.0)
    # day 0 open (100): floor(7050/100)=70 sh; fill = 100 + 0.005 half spread + 0.02 slip (2 bp) = 100.025
    # commission max(1, 0.35) = 1; cash = 7050 - 70*100.025 - 1 = 47.25
    # order cost = 1 + 70*0.025 = 2.75
    assert r['orders'] == 1
    assert r['costs'] == pytest.approx(2.75)
    assert r['eq'].iloc[0] == pytest.approx(47.25 + 70 * 100.0)
    assert r['eq'].iloc[1] == pytest.approx(47.25 + 70 * 110.0)
    assert r['eq'].iloc[2] == pytest.approx(47.25 + 70 * 120.0)


def test_simulate_signal_trades_next_open_not_signal_close(datadir):
    dates = ['2020-01-02', '2020-01-03', '2020-01-06', '2020-01-07']
    write_px(datadir, 'SPY', dates, [100.0, 100.0, 200.0, 200.0], [100.0, 100.0, 200.0, 200.0])
    sig = pd.Series([0, 1, 1, 1], index=pd.DatetimeIndex(dates))       # known at close of 2020-01-03
    w = {'SPY': lab.signal_next_open('SPY', sig)}
    r = lab.simulate(w, pd.Timestamp('2020-01-01'), pd.Timestamp('2020-12-31'), 'gross', start_usd=1000.0)
    # gross = fractional, no costs. Entry at the 2020-01-06 open (200), never at the signal close (100).
    assert r['eq'].iloc[1] == pytest.approx(1000.0)
    assert r['eq'].iloc[2] == pytest.approx(1000.0)                   # bought 5 sh at 200, close 200
    assert r['orders'] == 1


def test_metrics_cagr_maxdd_sharpe(monkeypatch):
    monkeypatch.setattr(lab, 'rf_daily', lambda idx: pd.Series(0.0, idx))
    idx = pd.to_datetime(['2020-01-01', '2020-01-02', '2020-01-03', '2020-01-06'])
    eq = pd.Series([100.0, 120.0, 90.0, 110.0], idx)
    m = lab.metrics(dict(eq=eq, orders=2, costs=0.0, turnover=0.0, years=2.0, inmkt=1.0, start_usd=100.0))
    assert m['cagr'] == pytest.approx(np.sqrt(1.1) - 1)
    assert m['mdd'] == pytest.approx(-0.25)
    # returns 1% then 3%: sharpe = sqrt(2) * sqrt(252)
    eq2 = pd.Series([10000.0, 10100.0, 10403.0], idx[:3])
    m2 = lab.metrics(dict(eq=eq2, orders=0, costs=0.0, turnover=0.0, years=1.0, inmkt=1.0, start_usd=1e4))
    assert m2['sharpe'] == pytest.approx(np.sqrt(504.0))


def test_rule_pass_a_or_b():
    b = dict(sharpe=0.5, cagr=0.09, mdd=-0.5)
    assert lab.rule_pass(dict(sharpe=0.8, cagr=0.05, mdd=-0.30), b) is True     # A
    assert lab.rule_pass(dict(sharpe=0.55, cagr=0.10, mdd=-0.45), b) is True    # B
    assert lab.rule_pass(dict(sharpe=0.8, cagr=0.05, mdd=-0.40), b) is False    # DD too deep for A, CAGR low for B
    assert lab.rule_pass(dict(sharpe=0.4, cagr=0.12, mdd=-0.55), b) is False
