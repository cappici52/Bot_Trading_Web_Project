import numpy as np
import pandas as pd
import pytest
from server.regime43 import BTC, DAY, state, plan, allocation


def test_priority_and_confirmation():
    assert state(-.04,.06,.9,.9,.1,4)=="down"
    assert state(.08,.03,.81,.9,.1,4)=="volatile"
    assert state(0,.02,.7,.8,.1,5)=="range"
    assert state(.1,.02,.7,.6,.1,3)=="alts"
    assert state(.1,.02,.7,.6,-.1,3)=="bitcoin"
    assert state(.1,.02,.7,.6,.1,2)=="bitcoin"
    with pytest.raises(ValueError):
        state(.1,.01,np.nan,.8,.1,4)
    for key,expected in zip(("down","range","volatile","bitcoin","alts"),(0,.5,.25,1,1)):
        weights = allocation(dict(state=key,leaders=["A","B","C"]),"router")
        assert sum(weights.values())==expected


def test_one_full_day_lag_and_context_only_eth():
    at = 1719792000000
    idx = pd.RangeIndex(at-210*DAY,at+9*DAY,DAY)
    t = np.arange(len(idx))
    close = pd.DataFrame({BTC:100+t+np.sin(t),**{s:10+t+np.cos(t+i) for i,s in enumerate("ABC")}},index=idx)
    volume = close*0+2e6
    eth = close.A*2
    dates = idx[-9:]
    original = plan(dates,close,volume,eth)
    assert original[0]["cut"]==at-2*DAY
    assert set(original[0]["leaders"])==set("ABC")
    close.loc[at-DAY:] *= .01
    volume.loc[at-DAY:] = 0
    eth.loc[at-DAY:] *= .01
    assert plan(dates,close,volume,eth)[0]==original[0]
