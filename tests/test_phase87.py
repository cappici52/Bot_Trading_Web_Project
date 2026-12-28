import numpy as np
import pytest

from server.entries87 import accepts, trial, RULES
from server.phase87 import compare, lower
from server.planner35 import levels, DAY, HOUR, MINUTE


def plan():
    return dict(**levels(100,2),atr=2,resistance=100.1,created=0,expires=HOUR,
                aligned=True,higher=False,style="day",blocks=[],possible=True)


def test_filters_require_closed_evidence():
    p = plan()
    bars = np.array([[100,101,98,99],[99,103,98,102]])
    assert accepts("dip",p,p,99.1,bars)
    assert not accepts("base",p,p,99.1,bars)
    assert accepts("reversal",p,p,100,bars)
    assert not accepts("reversal",p,p,100,bars[:1])
    assert not accepts("aligned",p,p,100,bars)
    assert accepts("aligned",p,dict(p,higher=True),100,bars)
    assert accepts("cost",p,p,100,bars)
    assert not accepts("cost",dict(**levels(100,.2),atr=.2),p,100,bars)


def test_retest_waits_for_breakout_close_and_caps_original_stop_loss():
    p = plan()
    bars = np.array([[101,102,100,101]]*5+[[100.2,101,95,99]])
    assert not accepts("retest",p,p,100.2,bars[:4])
    assert accepts("retest",p,p,100.2,bars[:5])
    until,status,row = trial("retest",p,{0:p,5*MINUTE:p},bars,0,len(bars)*MINUTE)
    assert status=="closed" and until==6*MINUTE
    assert row["net"]==pytest.approx(-p["risk"])
    assert p==plan()


def test_current_candle_high_cannot_confirm_its_own_entry():
    p = plan()
    prices = np.array([[100,101,98,99],[100,104,98,102]])
    assert trial("reversal",p,{0:p},prices,0,2*MINUTE)[1]=="pending"
    # Without a fill the last bar breaching TP2 cancels instead of closing at TP3.
    prices[1,1] = 111
    assert trial("reversal",p,{0:p},prices,0,2*MINUTE)[1]=="cancel"


def test_common_censoring_and_no_fill_cash():
    def row(base,other):
        def outcome(v):
            if v is None or v=="pending":
                return dict(state=v or "expired",result=None)
            return dict(state="closed",result=dict(net=v,stress=v-1,gross=v+1,reason="time",date=0))
        return dict(t=0,outcomes={k:outcome(base if k=="base" else other) for k in RULES})
    group = compare([row(7,None),row(-3,None),row(99,"pending"),row(None,4)],0,122*DAY,True)
    assert group["excluded"]==1 and group["scores"]["base"]["net"]==4
    d = group["scores"]["dip"]
    assert d["n"]==d["missed"]==d["avoided"]==d["added"]==1
    assert d["missedProfit"]==7 and d["avoidedLoss"]==3
    assert lower(np.ones(122))==122
    assert group["scores"]["base"]["baseBound"]==0
