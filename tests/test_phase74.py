import numpy as np
import pandas as pd
import pytest

from server.phase74 import classify, regime, simulate, MINUTE, HOUR, DAY, POLICY
from server.patterns71 import net


def test_priority_and_boundaries():
    assert classify(.03,.01)=="volatile"
    assert classify(-.03,.01)=="volatile"
    assert classify(.03,.009)=="strong"
    assert classify(.01,.009)=="up"
    assert classify(.009,.009)=="range"
    assert classify(-.01,.009)=="down"
    assert classify(np.nan,.001)=="missing"
    for k in ("volatile","down","missing"):
        assert POLICY[k][0]==0


def test_only_closed_btc_hours_and_no_backfill():
    idx = np.arange(-25*HOUR,HOUR,MINUTE)
    bars = pd.DataFrame(dict(close=np.repeat(np.linspace(100,105,26),60)),index=idx)
    original = regime(bars,MINUTE)
    assert original["state"]=="strong"
    bars.loc[0:,"close"]=2.
    assert original==regime(bars,MINUTE)
    assert regime(bars.drop(-2*MINUTE),MINUTE)["state"]=="missing"


def test_mixed_simultaneous_weights_exit_modes_and_cash():
    path = np.array([[100.,101.,99.,100.],[100.,101.,93.,97.],[110.,112.,105.,106.]])
    entries = [(0,s,path,1.) for s in "ABC"]
    choices = {(0,"A"):POLICY["strong"],(0,"B"):POLICY["range"],(0,"C"):POLICY["down"]}
    x = simulate(entries,"adaptive",0,DAY,decisions=choices)
    assert [t["budget"] for t in x["history"]]==[2500,1250]
    assert [t["why"] for t in x["history"]]==["time","stop"]
    assert x["final"]==pytest.approx(10000+2500*net(.10)+1250*net(-.05))
    assert simulate(entries,"adaptive",0,DAY,1.5,decisions=choices)["final"]<x["final"]
    flat = simulate(entries,"adaptive",0,DAY,decisions={(0,s):POLICY["down"] for s in "ABC"})
    assert flat["final"]==10000 and not flat["history"]
    choices[(0,"A")]=(.9,"hold")
    with pytest.raises(ValueError):
        simulate(entries,"adaptive",0,DAY,decisions=choices)
