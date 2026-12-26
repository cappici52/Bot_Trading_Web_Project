import pandas as pd
import pytest
from server.day32 import (COST, DAY, DAYS, EVALUATE, STEP, CAPITAL, plan, replay,
                          statistics, lower)


def signal(t):
    return dict(symbol="BTCUSDT",t=t,atr=1.,vol=.005,state="up")


def tape(t,n=40):
    idx = pd.RangeIndex(t,t+n*STEP,STEP)
    return {"BTCUSDT":pd.DataFrame(dict(open=100.,high=101.,low=99.,close=100.),index=idx)}


def test_risk_and_cost_filter():
    s = signal(EVALUATE)
    p = plan(s,100.,CAPITAL)
    assert p["risk"]<=50 and p["units"]*100*(1+COST)<=2500
    assert plan(dict(s,vol=.02),100.,CAPITAL)["risk"]<=25
    assert plan(dict(s,atr=.01),100.,CAPITAL) is None


def test_session_exit_and_no_overlap():
    t = EVALUATE+DAY-8*STEP
    x = tape(t)
    days,dd,trades = replay(x,[signal(t),signal(t+STEP)])
    assert len(trades)==1
    assert trades[0]["exitBar"]==EVALUATE+DAY-STEP
    assert len(days)==DAYS==300 and days[0]==pytest.approx(-trades[0]["cost"])
    assert days[1]==0 and dd>0
    result,r = statistics(days,dd,trades)
    assert result["net"]==pytest.approx(r[0])
    assert lower(r)<0
    assert replay(x,[signal(t)],COST*1.5)[0][0]<days[0]


def test_stop_first_and_day_limit():
    t = EVALUATE+10*STEP
    x = tape(t)
    x["BTCUSDT"].loc[:,["high","low"]] = [104.,97.]
    days,_,trades = replay(x,[signal(t+i*STEP) for i in range(6)])
    # The allocation cap puts each of the first two losses below 0.5%.
    assert len(trades)==3 and trades[0]["reason"]=="stop"
    assert days[0]<=-100
    gap = tape(t)
    gap["BTCUSDT"].loc[t+STEP,["open","low"]] = [94.,94.]
    assert len(replay(gap,[signal(t),signal(t+2*STEP)])[2])==1
    x["BTCUSDT"].loc[:,"low"] = 99.
    assert len(replay(x,[signal(t+i*STEP) for i in range(6)])[2])==3


def test_gap_and_timeout():
    t = EVALUATE+10*STEP
    x = tape(t)
    assert replay(x,[signal(t)])[2][0]["exitBar"]==t+35*STEP
    x["BTCUSDT"].loc[t+STEP,["open","low"]] = [95.,95.]
    trade = replay(x,[signal(t)])[2][0]
    assert trade["reason"]=="gap" and trade["exit"]==95.
    assert trade["profit"] < -trade["risk"]
