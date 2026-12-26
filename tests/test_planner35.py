from server.planner35 import *
import pytest


def test_closed_frames_ignore_future():
    t = 120*DAY
    series = {k:[Bar(t+i*step,100+i*.01,102,98,100+i*.01,3) for i in range(-250,3)]
              for k,step in LIVE_INTERVALS.items()}
    a = context(series,series["1h"],t)
    for k,v in series.items():
        v[-3:] = [Bar(b.time,500,500,500,500,1) for b in v[-3:]]
    assert context(series,series["1h"],t)==a
    assert a["bars"][-1]["time"]<t
    p = propose(a,101.,1.,2.,None,"missing",t)
    assert "flow" in p["blocks"] and "news" in p["blocks"] and p["action"]=="HOLD"
    series["1m"].pop(-6)
    with pytest.raises(ValueError):
        context(series,series["1h"],t)


def test_sizing_and_costs():
    p = levels(100,2)
    assert p["risk"]<=50 and p["investment"]<=2500
    assert p["profits"][1]==pytest.approx(p["rr"]*p["risk"])
    assert 1.25<p["rr"]<2 and levels(100,.01)["rr"]<0
    assert sum(WEIGHTS.values())==100
