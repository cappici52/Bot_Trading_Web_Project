import numpy as np
import pytest

from server import phase82
from server.exits73 import FEE, SLIP, DAY, TERM, MINUTE, simulate


def test_both_sides_charged_and_small_winner_flips():
    path = np.full((TERM//MINUTE+1,4),100.)
    path[-1] = 100.1
    normal = simulate([(0,"A",path,1.)],"hold",0,8*DAY)
    r = phase82.attribution(normal["history"][0],15)
    q = 2500/15/(100*(1+FEE)*(1+SLIP))
    assert r["fee"]==pytest.approx(q*FEE*(100*(1+SLIP)+100.1*(1-SLIP)))
    assert r["slip"]==pytest.approx(q*200.1*SLIP)
    assert r["gross"]==pytest.approx(.1*q)
    assert r["net"]<0 and r["flipped"]
    assert phase82.totals([r])["grossWins"]==1
    with pytest.raises(ValueError):
        phase82.attribution(dict(normal["history"][0],cost=0),15)


def test_counterfactual_resizes_following_entry(monkeypatch):
    path = np.full((TERM//MINUTE+1,4),100.)
    path[-1]=110
    trades = [(t,"A",path,1.) for t in (0,8*DAY)]
    decisions = {(t,s):(.25,"hold") for t,s,_,_ in trades}
    rows = [dict(t=t,fixedKeep=True,walkKeep=True) for t,_,_,_ in trades]
    base = simulate(trades,"hold",0,16*DAY)
    monkeypatch.setattr(phase82.phase81,"opportunities",
                        lambda *_:(trades,decisions,rows,base,False))
    prior = {m:dict(n=2,net=base["net"]) for m in phase82.phase81.METHODS}
    result = phase82.audit_asset("A",None,None,0,16*DAY,None,1,prior)["fixed"]
    assert result["scenarios"][0]==pytest.approx(10000*(1.025**2-1))
    assert result["scenarios"][0]>result["gross"]>result["net"]
    assert result["scenarios"][2]==pytest.approx(result["net"])
    assert result["flipped"]==0


def test_idle_sleeve_contributes_no_cost():
    assert phase82.totals([])==dict(n=0,fee=0.,slip=0.,net=0.,gross=0.,flipped=0,grossWins=0,wins=0)
