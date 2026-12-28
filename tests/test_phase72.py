import numpy as np
import pandas as pd
import pytest

from server.holds72 import GRID, HOLDS, HOUR, MINUTE, net, outcomes, disjoint
from server.phase72 import bootstrap, bounds, select, DAY


def history():
    idx = pd.RangeIndex(-25*HOUR,171*HOUR,MINUTE)
    bars = pd.DataFrame(dict(open=100.,high=100.,low=100.,close=100.,volume=1.,buy=.5),index=idx)
    bars.loc[-MINUTE,["close","high"]] = 102.
    return bars


def test_forward_limits_no_future_signal_leakage():
    bars = history()
    bars.loc[0, "high"] = 300.
    bars.loc[MINUTE, "low"] = 94.
    bars.loc[HOUR, "high"] = 109.
    bars.loc[HOUR+MINUTE, ["open","high","low"]] = [110.,160.,20.]
    x = outcomes(bars,"BTCUSDT",0,171*HOUR)
    assert list(x.index)==[0,HOUR,2*HOUR]
    row = x.iloc[0]
    assert row["breakout-price"]
    assert row.net1 == pytest.approx(net(.10))
    assert row.mfe1 == pytest.approx(.10)
    assert row.mae1 == pytest.approx(-.06)
    assert row.mfe4 == pytest.approx(.60)
    assert row.mae4 == pytest.approx(-.80)
    bars.loc[0:,["open","high","low","close"]] = 90.
    changed = outcomes(bars,"BTCUSDT",0,171*HOUR)
    pd.testing.assert_series_equal(x.loc[0,GRID],changed.loc[0,GRID])


def test_missing_minute_excludes_all_horizons_and_exit_range_excluded():
    bars = history()
    bars.loc[168*HOUR+MINUTE,"high"] = 200.
    assert outcomes(bars,"BTCUSDT",0,171*HOUR).loc[0,"mfe168"]==0
    assert outcomes(bars.drop(167*HOUR),"BTCUSDT",0,171*HOUR).empty


def test_first_per_asset_and_reentry_on_exit():
    t = np.array([0,0,1,3,4])*HOUR
    assert disjoint(t,["a","b","a","b","a"],4).tolist()==[True,True,False,False,True]


def test_paired_bounds_and_selection_exclude_small_samples_and_one_hour():
    idx = np.arange(60)*DAY
    x = pd.DataFrame(dict(stress1=.01,stress4=.02),index=idx)
    draw = bootstrap(0,60*DAY)
    b = bounds(draw,draw(x,4),x,4)
    assert b==pytest.approx(dict(cash=.02,edge=.01,market=0.))
    assert draw(x.iloc[:1],4) is None
    p = {"scores":{k:{str(h):dict(n=49,days=21,stress=.02) for h in HOLDS} for k in GRID}}
    p["scores"][GRID[0]]["1"]["n"] = 200
    assert select(p) is None
    p["scores"][GRID[1]]["4"] = dict(n=50,days=20,stress=.01)
    assert select(p)==[GRID[1],"4"]
