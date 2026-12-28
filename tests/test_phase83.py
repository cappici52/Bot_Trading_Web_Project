import numpy as np
import pandas as pd
import pytest

from server.bench83 import benchmark, targets, daily, holdings, DAY, MINUTE, CAPITAL, FEE, SLIP
from server.phase83 import combine, verdict, BENCH
from server.phase73 import lower_bound


def data(n):
    return pd.DataFrame(dict(buy=[100.]*n,mark=[100.]*n,lastOpen=[100.]*n),
                        index=pd.RangeIndex(0,n*DAY,DAY))


def test_signal_excludes_current_day_and_never_pads_history():
    days = data(3).index
    closes = pd.Series(100.,index=pd.RangeIndex(-200*DAY,3*DAY,DAY))
    closes.loc[-DAY] = 110.
    for method in ("sma","trend"):
        before = targets(closes,days,method)
        closes.loc[0] = 1.
        assert targets(closes,days,method)[0]==before[0]>0
        closes.loc[0] = 100.
    closes.loc[0] = 120.
    gaps = targets(closes.drop(-200*DAY),days,"sma")
    assert np.isnan(gaps[0]) and gaps[1]>0
    result = benchmark(data(3),"sma",gaps)
    assert result["missing"]==1 and result["exposure"][1]==0


def test_weekly_dca_has_no_deposits_and_liquidates():
    frame = data(15)
    frame.iloc[-1]=[100.,900.,110.]
    dca = benchmark(frame,"dca",scale=0)
    assert dca["n"]==3
    assert dca["exposure"][1]==pytest.approx(CAPITAL/3)
    assert dca["exposure"][8]==pytest.approx(2*CAPITAL/3)
    assert dca["curve"][-1]==pytest.approx(11000.)
    assert dca["exposure"][-1]==0
    assert benchmark(frame,"cash")["curve"]==[CAPITAL]*16


def test_buy_and_hold_costs_both_sides_and_signal_can_exit():
    frame = data(4)
    h = benchmark(frame,"hold")
    assert h["curve"][-1]==pytest.approx(CAPITAL*(1-SLIP)*(1-FEE)/((1+SLIP)*(1+FEE)))
    assert h["cost"]==pytest.approx(CAPITAL-h["curve"][-1])
    t = benchmark(frame,"trend",[1,1,0,-1])
    assert t["n"]==1 and t["exposure"][-2]==0
    assert t["curve"][-1]==h["curve"][-1]


def test_marks_and_reference_prices_are_distinct():
    frame = pd.DataFrame(dict(open=1.,close=2.),index=pd.RangeIndex(0,DAY,MINUTE))
    frame.loc[MINUTE,"open"]=5
    frame.loc[DAY-MINUTE,"open"]=7
    assert daily(frame,0,DAY).iloc[0].tolist()==[5,2,7]
    with pytest.raises(ValueError):
        daily(frame.drop(MINUTE),0,DAY)


def test_exposure_excludes_closed_positions_and_aggregates_equity():
    log = [dict(t=MINUTE,exit=2*DAY-MINUTE,entry=100.,budget=100*(1+FEE)*(1+SLIP))]
    assert holdings(log,data(3))==pytest.approx([0,100,0,0])
    cash = benchmark(data(3),"cash")
    hold = benchmark(data(3),"hold",scale=0)
    for row in (cash,hold):
        row["stress"] = row["curve"]
    stats,_ = combine([cash,hold])
    assert stats["exposure"]==pytest.approx(1/3)


def test_all_controls_and_adjusted_tail():
    curve = np.exp(np.sin(np.arange(46)))
    assert lower_bound(45,comparisons=30)(curve,1)<=lower_bound(45)(curve,1)
    scores = {k:dict(net=0) for k in BENCH}
    bounds = {}
    for k in ("original","fixed","walk"):
        scores[k]=dict(net=.1)
        bounds[k]={b:.02 for b in BENCH}
    bounds["walk"]["cash"]=0
    assert verdict({"a":dict(scores=scores,bounds=bounds)})==dict(original=True,fixed=True,walk=False)
