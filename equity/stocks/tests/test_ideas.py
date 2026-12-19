"""Offline tests for ideas.py building blocks (RSI, mean-reversion signal, calendar rules, weight merge)."""
import numpy as np
import pandas as pd
import pytest

import lab
import ideas
from test_lab import write_px


@pytest.fixture
def datadir(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, 'DATA', str(tmp_path))
    monkeypatch.setattr(lab, '_cache', {})
    return tmp_path


def test_rsi_extremes_and_balanced():
    assert ideas.rsi(pd.Series([1.0, 2, 3, 4]), 2).iloc[-1] == pytest.approx(100.0)   # only up moves
    assert ideas.rsi(pd.Series([4.0, 3, 2, 1]), 2).iloc[-1] == pytest.approx(0.0)     # only down moves
    # up 1 then down 1: both EWMAs equal 0.5 -> RS = 1 -> RSI 50
    assert ideas.rsi(pd.Series([10.0, 11, 10]), 2).iloc[-1] == pytest.approx(50.0)


def test_mr_down_closes_signal_and_next_open_weights(datadir):
    dates = pd.bdate_range('2020-01-01', periods=8)
    closes = [10.0, 11, 10, 9, 8, 9, 10, 9]
    write_px(datadir, 'SPY', dates, closes, closes)
    s = ideas.mr_signal('SPY', 'down', 3, trend=False, exit='upclose')
    # 3 consecutive down closes complete on index 4; first up close (index 5) exits
    assert list(s) == [0, 0, 0, 0, 1, 0, 0, 0]
    w = ideas.mr('SPY', 'down', 3, trend=False, exit='upclose')['SPY']
    assert list(w.w_id) == [0, 0, 0, 0, 0, 1, 0, 0]        # order at the NEXT open: no look-ahead
    assert list(w.w_on) == list(w.w_id)


def test_sell_in_may_holds_nov_to_apr(datadir):
    dates = ['2020-04-29', '2020-04-30', '2020-05-01', '2020-10-30', '2020-11-02']
    write_px(datadir, 'SPY', dates, [1.0] * 5, [1.0] * 5)
    w = ideas.sell_in_may()['SPY']
    assert list(w.w_id) == [1, 1, 0, 0, 1]
    assert list(w.w_on) == [1, 0, 0, 1, 0]


def test_wmax_takes_elementwise_maximum():
    idx = pd.RangeIndex(3)
    a = {'SPY': pd.DataFrame({'w_id': [0.0, 1.0, 0.0], 'w_on': [0.0, 0.0, 0.5]}, index=idx)}
    b = {'SPY': pd.DataFrame({'w_id': [1.0, 0.0, 0.0], 'w_on': [0.0, 0.5, 0.0]}, index=idx)}
    out = ideas.wmax(a, b)['SPY']
    assert list(out.w_id) == [1.0, 1.0, 0.0] and list(out.w_on) == [0.0, 0.5, 0.5]


def test_overnight_variants(datadir):
    dates = pd.bdate_range('2020-01-01', periods=3)
    write_px(datadir, 'SPY', dates, [1.0] * 3, [1.0] * 3)
    on = ideas.overnight('SPY')['SPY']
    assert list(on.w_id) == [0, 0, 0] and list(on.w_on) == [1, 1, 1]
    idn = ideas.overnight('SPY', intraday=True)['SPY']
    assert list(idn.w_id) == [1, 1, 1] and list(idn.w_on) == [0, 0, 0]
