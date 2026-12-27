import pytest
import numpy as np
from server.risk52 import volatility, limit, drawdown, episodes, analyze, assess
from server.rules50 import simulate


def test_volatility_has_gap_and_no_future():
    bars = {i:(1.,100.+i/10) for i in range(-170,3)}
    x = volatility(bars,0,1)
    for i in range(-1,3):
        bars[i] = (1,9999)
    assert volatility(bars,0,1)==x
    del bars[-170]
    with pytest.raises(KeyError):
        volatility(bars,0,1)
    assert limit({"vol":0})==1 and limit({"vol":.8})==.5


def test_holding_across_partial_sales_and_gap():
    def point(weight,ret):
        return dict(weight=weight,daily=ret)
    r = episodes([point(.4,.1),point(.2,.1),None,point(.8,-.1),point(0.,0)])
    assert r["count"]==2 and r["wins"]==1
    assert r["without"]==pytest.approx(-.1)
    assert r["net"]==pytest.approx(1.21*.9-1)
    assert episodes([])["share"] is None


def test_drawdown_recovery_uses_marks():
    s = [dict(nav=x) for x in (11000,8800,10000,11100)]
    assert drawdown(s)==dict(dd=pytest.approx(-.2),peak=1,trough=2,recovered=4)
    assert drawdown(s+[None,dict(nav=5000)])["recovered"] is None
    assert drawdown([dict(nav=12000)])["trough"] is None


def test_volatility_target_reconciles_and_default_unchanged():
    row = dict(trend7=True,trend14=True,trend28=True,open=100,end=100,vol=1.)
    rows = [row]*6
    assert simulate(rows,.0015)[0][-1]["weight"]==pytest.approx(1)
    assert simulate(rows,.0015,target_limit=limit)[0][-1]["weight"]==pytest.approx(.4)
    result,daily = analyze(rows,np.zeros(6),True)
    assert sum(s["excess"] for s in result["states"].values())==pytest.approx(np.log1p(daily).sum())
    assert result["net"]==pytest.approx(-result["costs"]/10000)
    assert result["stress"]<result["net"]


def test_all_gates():
    old = dict(net=.1,stress=.05,dd=-.4)
    improved = dict(net=.3,stress=.2,dd=-.2,without=.1)
    assert assess(old,improved,old,.9,dict(base=.01,hold=.01))==[]
    assert assess(old,improved,old,.89,dict(base=0,hold=None))==["coverage","base","hold"]
