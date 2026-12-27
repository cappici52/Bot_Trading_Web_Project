import numpy as np
import pandas as pd
from server.signals56 import signals, outcomes, schedule, DAY
from server.archive56 import START, SPLIT, TEST, DEV, PREVIOUS


def bars():
    prices = np.arange(100., 180.)
    return pd.DataFrame(dict(open=prices, high=prices, low=prices, close=prices),
                        index=np.arange(-71, 9)*DAY)


def test_future_and_btc():
    x = bars()
    t = np.array([0])
    btc = x*1
    before = signals(x, btc, t)
    assert {k for k,v in before.items() if v[0]} == {"all","trend","breakout","multi"}
    x.loc[-DAY:] *= 10
    btc.loc[-DAY:] *= .1
    assert signals(x, btc, t) == before
    btc.loc[-2*DAY,"close"] *= .95
    assert signals(x, btc, t)["relative"][0]
    x.loc[-2*DAY,"close"] = 10
    assert signals(x, btc, t)["revert"][0]
    x.loc[-2*DAY,"close"] = 200
    assert signals(x, btc, t)["volatility"][0]


def test_gaps_fees_and_boundary():
    x = bars()
    t = np.array([0])
    valid, r = outcomes(x,t)
    assert valid[0] and r["normal"][0] == 178/171*.9985/1.0015-1
    assert r["stress"][0] < r["normal"][0]
    assert not outcomes(x.drop(DAY), t)[0][0]
    assert not signals(x.drop(-7*DAY), x, t)["all"][0]
    assert schedule(START,SPLIT)[-1]+7*DAY < SPLIT
    assert not set(TEST).intersection(DEV+PREVIOUS)
