import numpy as np
import pytest

from server import phase78
from server.exits73 import TERM, DAY, MINUTE, simulate
from server.exits78 import legs, replay, RULES
from server.patterns71 import net


def bars():
    return np.full((TERM//MINUTE+1,4),100.)


def test_break_even_costs_next_minute_and_gap():
    p = bars()
    p[0] = [100,105,98,104]
    p[1] = [104,105,100,102]
    for scale in (1,1.5):
        _,i,price,_ = legs(p,"hold","even",1,scale)[0]
        assert i==1 and net(price/100-1,scale)==pytest.approx(0)
    p[1,0]=99
    assert legs(p,"hold","even",1)[0][2]==99


def test_partial_ambiguous_stop_and_deadline():
    p = bars()
    p[1] = [100,104,93,101]
    assert legs(p,"stop5","partial",1)==[(1.,1,95.,"stop")]
    p[1]=100
    p[-1]=[102,200,50,110]
    assert legs(p,"hold","partial",1)==[(1.,10080,102.,"time")]


def test_trailing_stops_use_prior_high_and_closed_atr():
    p = bars()
    p[0] = [100,110,98,109]
    p[1] = [109,111,99,100]
    assert legs(p,"hold","trail",1)[0][1:3]==(1,104.5)
    assert legs(p,"hold","atr",1)[0][1:3]==(1,107.)
    p[1]=100
    p[5040,2]=96
    assert legs(p,"hold","decay",1)[0][1:3]==(5040,97.)


def test_shared_ledger_marks_partial_and_charges_both_sales():
    p = bars()
    p[1]=[100,103,99,102]
    p[2:]=102
    p[-1]=110
    trades = [(0,"A",p,1.),(2*MINUTE,"B",bars(),1.)]
    d = {(t,s):(.25,"hold") for t,s,_,_ in trades}
    result = replay(trades,d,0,8*DAY,"partial")
    a,b = result["log"]
    assert a["net"]==pytest.approx((net(.03)+net(.10))/2)
    from server.exits73 import FEE, SLIP
    half = 1250/100/(1+FEE)/(1+SLIP)
    assert b["budget"]==pytest.approx(.25*(7500+half*(103*(1-FEE)*(1-SLIP)+102)))
    assert a["cost"]==pytest.approx(half*13-2500*a["net"])
    original = simulate(trades,"hold",0,8*DAY,decisions=d)
    assert replay(trades,d,0,8*DAY,"original")["curve"]==pytest.approx(original["curve"])


def test_selection_and_attribution_are_frozen(tmp_path,monkeypatch):
    monkeypatch.setattr(phase78,"ROOT",tmp_path)
    dev = dict(scores={k:dict(stress=0) for k in RULES})
    dev["scores"]["atr"]["stress"]=.1
    assert phase78.select(dev)=="atr"
    phase78.lock_json("pick.json",dev)
    dev["scores"]["even"]["stress"]=.3
    with pytest.raises(ValueError):
        phase78.lock_json("pick.json",dev)
    def log(a,b):
        return [dict(t=t,symbol="A",budget=100,net=v) for t,v in enumerate((a,b))]
    effect = phase78.impact(log(-.05,.2),log(0,.1))
    assert effect==dict(saved=5,missed=10,rescued=1,large=1,lost=10)
