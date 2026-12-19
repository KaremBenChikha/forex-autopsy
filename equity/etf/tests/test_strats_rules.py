"""Pass rule (run.py) and strategy weights (strats.py) on toy series. run.py has no import-time work."""
import types
import numpy as np
import pandas as pd
import pytest

import run as runmod
import strats as S


def test_pass_rule_A_B_F():
    spy = dict(sharpe=0.50, cagr=0.09, maxdd=-0.50)
    # A: Sharpe >= 0.5 + 0.2 and |DD| 0.30 <= 2/3 * 0.50 = 0.3333
    assert runmod.passes(dict(sharpe=0.80, cagr=0.05, maxdd=-0.30), spy) == 'A'
    # B: Sharpe gap too small for A, but CAGR >= SPY and |DD| <= SPY's
    assert runmod.passes(dict(sharpe=0.55, cagr=0.10, maxdd=-0.45), spy) == 'B'
    # F: better Sharpe by 0.3 but drawdown 0.40 > 0.3333 (fails A) and CAGR below SPY (fails B)
    assert runmod.passes(dict(sharpe=0.80, cagr=0.05, maxdd=-0.40), spy) == 'F'
    # F: higher CAGR but deeper drawdown than SPY
    assert runmod.passes(dict(sharpe=0.40, cagr=0.12, maxdd=-0.55), spy) == 'F'


def toy_data(n=300):
    """SPY rises 1/day for 290 days then falls; IEF flat. Plus alternating +-2% / +-1% series for riskparity."""
    idx = pd.bdate_range('2018-01-01', periods=n)
    spy = np.where(np.arange(n) < 290, 100.0 + np.arange(n), 100.0 + 289 - 5.0 * (np.arange(n) - 289))
    flat = np.full(n, 100.0)
    alt = lambda r: 100 * np.cumprod(1 + np.where(np.arange(n) % 2 == 0, r, -r))
    A = pd.DataFrame({'SPY': spy, 'IEF': flat, 'VOL2': alt(0.02), 'VOL1': alt(0.01)}, index=idx)
    return types.SimpleNamespace(A=A, idx=idx, tk=list(A.columns), r_bill=pd.Series(0.0, idx))


def test_overlay_dsma_weights_follow_trend():
    d = toy_data()
    W = S.overlay(d, dict(filt='dsma', days=5, freq='D', off='IEF'))
    assert W.index[0] == d.idx[260]                       # needs >260 days of history
    on = W.loc[d.idx[280]]                                # rising: last close above 5-day mean
    assert on['SPY'] == 1.0 and on['IEF'] == 0.0
    off = W.loc[d.idx[295]]                               # falling: last close below 5-day mean
    assert off['SPY'] == 0.0 and off['IEF'] == 1.0


def test_overlay_uses_only_data_up_to_signal_date():
    # Changing prices after t must not change the weight dated t.
    d = toy_data()
    base = S.overlay(d, dict(filt='dsma', days=5, freq='D'))
    d2 = toy_data(); d2.A.loc[d2.idx[281]:, 'SPY'] = 1.0
    alt = S.overlay(d2, dict(filt='dsma', days=5, freq='D'))
    t = d.idx[280]
    pd.testing.assert_series_equal(base.loc[t], alt.loc[t])


def test_riskparity_inverse_vol_weights():
    d = toy_data()
    W = S.riskparity(d, dict(univ=['VOL2', 'VOL1'], freq='D'))
    row = W.iloc[-1]
    # vol ratio exactly 2 over an even window -> weights 1/3 (VOL2) and 2/3 (VOL1)
    assert row['VOL2'] == pytest.approx(1 / 3)
    assert row['VOL1'] == pytest.approx(2 / 3)
    assert row['SPY'] == 0.0 and row['IEF'] == 0.0
