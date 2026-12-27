import numpy as np
import pandas as pd
import pytest
from server.rotation65 import BTC, CAPITAL, GRID, WINDOWS, momentum, targets, simulate


def test_closed_only_and_liquidity():
    x = pd.DataFrame({BTC:[10.]*100, "A":np.arange(1.,101.),"B":np.arange(1.,101.)})
    volume = x*0+1e6
    volume["B"] = 1.
    before = momentum(x,volume,90)
    assert before.loc[98,"A"]>0 and np.isnan(before.loc[98,"B"])
    x.loc[97:] *= 10
    volume.loc[97:] = 0
    pd.testing.assert_frame_equal(before.loc[:98],momentum(x,volume,90).loc[:98])
    assert not set(WINDOWS["dev"][2]) & set(WINDOWS["test"][2])
    assert len(GRID)==9


def test_slots_cash_ties_and_frequency():
    scores = pd.DataFrame({"C":[.3]*16,"A":[.3]*16,"B":[.3]*16,"D":[.1]*16})
    scores.loc[7] = np.nan
    scores.loc[14,["C","A","D"]] = np.nan
    plan = targets(scores,scores.index,7)
    assert list(plan)==[0,7,14] and list(plan[0])==["A","B","C"]
    assert plan[7]=={} and plan[14]=={"B":1/3}


def test_btc_roundtrip_and_no_double_charge():
    prices = pd.DataFrame({BTC:[10.,10.,12.]})
    rate = .0015
    curve,log = simulate(prices,{0:{BTC:1.},1:{BTC:1.}},rate)
    assert curve[-1]==pytest.approx(CAPITAL*1.2*(1-rate)/(1+rate))
    assert log["history"][1]["fee"]==pytest.approx(0.)
    assert log["fees"]==pytest.approx(log["turnover"]*rate)
    flat,log = simulate(prices,{0:{}},rate)
    assert (flat==CAPITAL).all() and log["fees"]==0
    with pytest.raises(ValueError):
        simulate(prices,{0:{"other":.5}},rate)
