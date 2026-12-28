import numpy as np
import pandas as pd
import pytest
from server.patterns71 import GRID, HOUR, MINUTE, features, samples, net
from server.phase71 import choose, evidence, DAY


def candles():
    idx = pd.RangeIndex(-25*HOUR, 4*HOUR, MINUTE)
    bars = pd.DataFrame(dict(open=100.,high=100.,low=100.,close=100.,volume=1.,buy=.4),index=idx)
    bars.loc[-HOUR:-MINUTE,["volume","buy"]] = [2.,1.2]
    bars.loc[-MINUTE,["high","close"]] = 102.
    return bars


def test_future_changes_labels_only_and_hour_is_delayed():
    bars = candles()
    bars.loc[0,"open"] = 103.
    bars.loc[HOUR+MINUTE,"open"] = 102.
    original = samples(bars,"BTCUSDT",0,4*HOUR)
    assert original.index.tolist()==[0,HOUR,2*HOUR]
    row = original.iloc[0]
    assert row["breakout-pressure"] and row.relative==2 and row.buyShare==pytest.approx(.6)
    assert row.gross==pytest.approx(.02) and row.move=="surge"
    bars.loc[0:,["open","high","low","close","volume","buy"]] = [80.,80.,80.,80.,1.,.2]
    changed = samples(bars,"BTCUSDT",0,4*HOUR)
    cols = GRID+["relative","buyShare","regime","change","daily"]
    pd.testing.assert_series_equal(original.loc[0,cols],changed.loc[0,cols])
    assert changed.loc[0,"gross"]==0


def test_gap_never_filled_and_stress_is_more_expensive():
    bars = candles()
    for t in (-MINUTE,MINUTE,2*HOUR-MINUTE):
        assert 0 not in samples(bars.drop(t),"ETHUSDT",0,4*HOUR).index
    assert net(0,1.5)<net(0)<0
    assert net(0)==pytest.approx(.999*.9995/(1.001*1.0005)-1)


def test_pullback_and_reversion_use_prior_prices():
    bars = pd.DataFrame(dict(high=101.,close=100.,volume=1.,buy=.6),index=np.arange(26)*HOUR)
    bars.loc[23*HOUR,["close","high"]] = 103.
    bars.loc[24*HOUR,["close","high"]] = 102.
    bars.loc[25*HOUR,"close"] = 90.
    x = features(bars)
    assert x.loc[25*HOUR,"pullback"] and x.loc[26*HOUR,"reversion"]
    assert not x.loc[26*HOUR,"reversion-volume"]


def test_selection_minimums_and_paired_daily_blocks():
    scores = {k:dict(n=49,days=30,stress=.01) for k in GRID}
    assert choose(scores) is None
    scores[GRID[1]] = dict(n=50,days=20,stress=-.01)
    assert choose(scores)==GRID[1]
    df = pd.DataFrame({"stress":[.01,-.01]*40},index=np.repeat(np.arange(40)*DAY,2))
    lower = evidence(df,0,40*DAY)
    assert lower(np.ones(80))==pytest.approx((0.,0.))
    assert lower(np.tile([True,False],40))==pytest.approx((.01,.01))
    assert lower(np.zeros(80))==(None,None)
