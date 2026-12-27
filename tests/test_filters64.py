import numpy as np
import pandas as pd
import pytest

from server.archive64 import DEV, TEST, START, STEP, window
from server.filters64 import flags, indicators, segments, wilder
from server.exits63 import signals, regimes, WIDTH


def test_regime_boundaries():
    assert flags("flat",25,.03,.03)==dict(all=True,btc=False,adx=True,vol=False,combined=False)
    assert flags("down",25,.04,.03)["combined"]
    with pytest.raises(ValueError):
        flags("up",25,np.nan,.03)
    b = pd.DataFrame(dict(close=[100.]*42+[105.,95.,106.,94.]))
    assert regimes(b).tail(4).tolist()==["flat","flat","up","down"]


def test_closed_indicators_and_prior_volatility():
    x = pd.DataFrame(index=np.arange(200*16)*STEP)
    x["open"] = 100+np.arange(len(x))**1.1
    x["close"] = x.open
    x["high"],x["low"] = x.open+1,x.open-1
    first = indicators(signals(x))
    assert first.adx.iloc[-1]==pytest.approx(100)
    assert first["median"].iloc[-1]==pytest.approx(first.vol.iloc[-85:-1].median())
    t = 180*WIDTH
    x.loc[t:] *= .01
    pd.testing.assert_frame_equal(first.loc[:t],indicators(signals(x)).loc[:t])
    assert len(list(segments(x.drop(100*WIDTH))))==2
    assert wilder(pd.Series([1.,3.,5.]),2).iloc[-1]==3.5


def test_disjoint_cohorts():
    a,b=window("first"),window("second")
    assert a[1]<=b[0]<b[1]<=START
    assert not set(a[2]+b[2])&set(DEV+TEST)
    assert not set(a[2])&set(b[2])
