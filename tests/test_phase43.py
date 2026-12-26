import numpy as np
import pandas as pd
import pytest
from server.phase43 import replay, lower, paths, BTC


def test_trade_costs_and_state_attribution():
    x = pd.DataFrame({BTC:[100,120,60,120]})
    log = [dict(at=0,state="bitcoin"),dict(at=1,state="down"),dict(at=2,state="range")]
    curve,row,events = replay(x,log,"router",0)
    assert list(curve)==[10000,12000,12000,18000]
    assert [e["pnl"] for e in events]==[2000,0,6000]
    assert np.isclose(row["net"],.8)
    for key in ("cash","basket","btc","router"):
        _,r,h = replay(x,log,key,.0015)
        assert np.isclose(sum(e["pnl"] for e in h),r["net"]*10000)
    assert replay(x,log,"cash",.0015)[1]["net"]==0


def test_unchanged_basket_no_rebalance_and_invalid_asset_rejected():
    x = pd.DataFrame(dict(A=[10,30,10],B=[10,5,10],C=[10,20,10]))
    log = [dict(at=i,state="alts",leaders=list("ABC")) for i in range(2)]
    assert np.isclose(replay(x,log,"router",0)[1]["turnover"],2.)
    log[1]["leaders"] = ["ETH","A","C"]
    with pytest.raises(ValueError):
        replay(x,log,"router",0)


def test_bound_counts_initial_cost_once():
    ref = np.ones(366)
    sample = np.exp(np.arange(366)*.001)
    assert np.isclose(lower(sample,ref,paths(365)),np.expm1(.365))
    assert lower(ref,ref,paths(365))==0
