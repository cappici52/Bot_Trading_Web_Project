import pandas as pd
import numpy as np
import pytest
from server.diagnose31 import (regime, wider, attribution, reconcile, interval, scenarios,
                               CUTS, DAY, COST, replay)


def test_attribution_after_stop_excludes_exit_day_and_days_past_term():
    index = pd.RangeIndex(0,12*DAY,DAY)
    close = pd.DataFrame({"A":[100.,100.,99.,100.,99.,99.,99.,99.,99.,99.,99.,112.]},index=index)
    high = close.copy()
    high.iloc[2] = 120
    s = pd.Series(["down"]+["up"]*11,index=index)
    trade = dict(start=DAY,end=2*DAY,symbol="A",reason="gap",entry=100.,price=93.,
                 units=1.,stop=94.,target=112.,profit=-7.2895)
    out = attribution(dict(close=close,high=high),s,[trade],"breakout")
    assert out["recovery"]==dict(stops=1,observed=1,recovered=1,target=0)
    assert out["market"]["down"]["net"]==pytest.approx(-7.2895)
    assert out["top3"] is None
    assert attribution(dict(close=close,high=high),s,[trade],"reversion")["recovery"]["observed"]==0


def test_causal_regime_and_fixed_risk():
    btc = pd.Series([100.]*50+[112.,80.,100.])
    assert regime(btc).iloc[-3:].tolist()==["up","down","range"]
    assert regime(btc.iloc[:51]).equals(regime(btc).iloc[:51])
    p = wider(100.,5.,10000.,10000.)
    assert p["stop"]==90 and p["target"]==115 and p["risk"]==pytest.approx(100)
    assert interval(np.zeros(21))==[0.,0.]
    assert interval(np.ones(21))==pytest.approx([1.,1.])


def test_reconcile_refuses_mismatch_and_delayed_cross_fold():
    dates = pd.RangeIndex(CUTS[0]-55*DAY,CUTS[-1],DAY)
    c = pd.DataFrame({"A":100.},index=dates)
    x = dict(open=c,low=c,high=c,close=c,volume=c*100000)
    mask = c<0
    for cut in CUTS:
        mask.loc[cut-2*DAY] = True
    curve,_,folds,cost,rows = replay(x,c*.04,mask,"trend",COST,all_trades=True)
    assert rows==[]
    results = scenarios(x,c*.04,mask,"trend",regime(c.A),curve)
    assert results["delay"]["n"]==0
    base = dict(cost=0,net=0,dd=0,n=0,wins=0,folds=folds)
    assert reconcile(base,curve,folds,cost,rows)["n"]==0
    with pytest.raises(ValueError):
        reconcile(dict(base,net=.01),curve,folds,cost,rows)


def test_no_change_to_phase31_default_examples():
    dates = pd.RangeIndex(CUTS[0]-55*DAY,CUTS[-1],DAY)
    c = pd.DataFrame({"A":100.},index=dates)
    x = dict(open=c,low=c,high=c,close=c,volume=c*100000)
    args = (x,c*.04,c>0,"trend",COST)
    normal = replay(*args)
    trace = replay(*args,all_trades=True)
    assert len(trace[-1])>3 and normal[-1]==trace[-1][-3:]
    np.testing.assert_array_equal(normal[0],trace[0])
