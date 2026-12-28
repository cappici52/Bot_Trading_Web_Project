import numpy as np
import pandas as pd
import pytest

from server.regime89 import (DAY, HOUR, MINUTE, FILTERS, FACTORS, closed_frames,
                             factors, score, select, passed, lower)
from server.planner35 import context


def test_mid_quarter_factor_snapshot_rejects_gaps_and_ignores_future():
    t = 80*DAY+HOUR+10*MINUTE
    times = pd.RangeIndex(0,t+HOUR,MINUTE)
    x = 100.+np.arange(len(times))*.0001
    bars = pd.DataFrame(dict(open=x,high=x+1,low=x-1,close=x,volume=1.),index=times)
    ref = bars.copy()
    bars.loc[80*DAY:80*DAY+HOUR-1,"volume"] = 2.
    frames = closed_frames(bars,t)
    c = context(frames,frames["1h"],t)
    p = dict(created=t,atr=c["atr"],resistance=c["resistance"],entry=c["close"])
    before = factors(bars,ref,"ETHUSDT",p)
    assert before["volume"]=="active" and before["relative"]=="weaker"
    assert all(before[k] in vs for k,vs in FACTORS.items())
    bars.loc[t:] *= 10
    assert before==factors(bars,ref,"ETHUSDT",p)
    assert factors(bars,bars,"BTCUSDT",p)["relative"]=="benchmark"
    with pytest.raises(ValueError,match="Incomplete"):
        factors(bars.drop(t-MINUTE),ref,"ETHUSDT",p)


def test_stronger_uses_only_closed_hour_and_btc_reference():
    t = 80*DAY+10*MINUTE
    ix = pd.RangeIndex(0,t,MINUTE)
    frame = pd.DataFrame(dict(open=100.,high=102.,low=98.,close=100.,volume=1.),index=ix)
    btc = frame.copy()
    frame.loc[80*DAY-MINUTE,"close"] = 101.
    frame.loc[80*DAY:,"close"] = 99.
    p = dict(created=t,atr=4.,resistance=102.,entry=101.)
    assert factors(frame,btc,"SOLUSDT",p)["relative"]=="stronger"


def test_losing_skips_zero_and_utc_pairing():
    rows = [dict(at=i*DAY,net=v,gross=v+1,stress=v-1,tags=[tag])
            for i,v,tag in [(0,5,"market/up"),(0,-3,"market/range"),(65,2,"market/up")]]
    s = score(rows,"market/up",0,120*DAY,True)
    assert s["net"]==7 and s["stress"]==5 and s["halves"]==[[5,4],[2,1]]
    assert s["n"]==2 and s["dates"]==2 and s["baseBound"]==0
    assert not passed(s)
    assert lower(np.ones(91))==91
    assert score(rows,"market/down",0,120*DAY)["n"]==0


def test_selection_excludes_absent_and_no_op_rules():
    def period(x,y):
        scores = {k:dict(n=0,stress=0) for k in FILTERS}
        scores.update(all=dict(n=30,stress=-5))
        scores["market/up"] = dict(n=15,stress=x)
        scores["market/range"] = dict(n=15,stress=y)
        scores["1d/rising"] = dict(n=30,stress=1000)
        return dict(scores=scores)
    assert select({"a":period(100,1),"b":period(-2,2)})=="market/range"
    assert "relative/benchmark" not in FILTERS


def test_checks_require_positive_halves_and_bounds():
    row = dict(n=100,baseBound=1,cashBound=1,halves=[[1,1],[1,1]])
    assert passed(row)
    for bad in [dict(n=99),dict(baseBound=0),dict(cashBound=-1),dict(halves=[[1,0],[1,1]])]:
        assert not passed(dict(row,**bad))
