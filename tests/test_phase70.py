import numpy as np
import pandas as pd
import pytest

from server.entries70 import (GRID, BASE, DAY, HOUR, MINUTE, plan, opportunities,
                              factors, score)
from server.phase70 import evaluate, select, stats


def test_frozen_levels_do_not_use_future_or_decision_minute():
    idx = np.arange(HOUR-225*MINUTE,DAY,MINUTE)
    bars = pd.DataFrame(dict(open=100.,high=105.,low=95.,close=100.),index=idx)
    t, context, path = next(opportunities(bars,0,DAY))
    assert context == (100.,95.,105.,10.)
    assert min(path)==t+MINUTE and max(path)==t+239*MINUTE
    bars.loc[t:]*=2
    assert next(opportunities(bars,0,DAY))[1] == context
    assert next(opportunities(bars.drop(t+MINUTE),0,DAY))[2] is None
    assert [x[0] for x in opportunities(bars,0,DAY)] == [i*HOUR for i in (1,5,9,13,17)]


def test_risk_budget_and_net_targets():
    c = (105,100,115,2)
    assert len(GRID)==16
    for key,(mode,protection,target) in GRID.items():
        p = plan(0,c,key)
        assert p["entry"] == (101 if mode=="support" else 104)
        assert p["stop"] == (99.5 if protection=="structure" else p["entry"]-3)
        buy,sell = factors(1)
        cost = buy*p["entry"]
        risk = cost-sell*p["stop"]
        assert cost*p["units"]<=2500.000001 and risk*p["units"]<=50.000001
        if target=="resistance":
            assert p["targets"][-1]==115
        else:
            assert (sell*p["targets"][-1]-cost)/risk == pytest.approx(float(target))
    assert plan(0,(105,100,105,2),"pullback-structure-resistance") is None
    assert plan(0,(100.5,100,105,2),"pullback-atr-2") is None


def test_stress_keeps_same_trade_and_stop_first():
    p = plan(0,(105,100,115,2),"support-atr-2")
    for key in (BASE,"support-atr-2"):
        p = plan(0,(105,100,115,2),key)
        net,stress = score(p,{MINUTE:(101,120,95,100)})
        buy,sell = factors(1)
        assert net == pytest.approx(p["units"]*(98*sell-101*buy))
        assert stress<net<0
        with pytest.raises(ValueError):
            score(p,{})


def test_selection_and_paired_bootstrap_use_all_opportunities():
    k = next(iter(GRID))
    rows = [(i*DAY,"BTCUSDT",{k:(2.,1.) if i%2 else None,BASE:None}) for i in range(120)]
    a = stats(rows,k)
    assert a["mean"]==2 and a["normal"]==1 and a["stress"]==.5
    scores = {key:dict(a,n=49,stress=100) for key in GRID}
    assert select(scores) is None
    scores[k] = a
    assert select(scores)==k
    assert evaluate(rows,0,0,120*DAY,scores,k)["failed"]==[]
    for _,_,values in rows:
        values[BASE]=values[k]
    assert evaluate(rows,0,0,120*DAY,scores,k)["failed"]==["edge"]
