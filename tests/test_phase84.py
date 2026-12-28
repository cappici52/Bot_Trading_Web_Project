import math

import numpy as np
import pandas as pd
import pytest

from server.risk84 import ratios, passive, attribution, CAPITAL, MINUTE, FEE, SLIP
from server.phase84 import CONTROLS, BOTS, verdict


def test_risk_metrics_include_flat_days_and_undefined_cash():
    r = ratios([100.,110.,99.,99.])
    assert r["vol"]==pytest.approx(.1*math.sqrt(365))
    assert r["sharpe"]==pytest.approx(0)
    assert r["sortino"]==pytest.approx(0)
    assert ratios([1.,1.,1.])==dict(vol=0.,sharpe=None,sortino=None)
    assert ratios([100.,110.,121.])["sortino"] is None
    r = ratios([100.,120.,108.,108.])
    assert r["sortino"]==pytest.approx(math.sqrt(365/3))


def test_common_entry_budget_dca_and_reentry():
    data = pd.DataFrame(dict(buy=[100.]*8,mark=[100.]*8,lastOpen=[100.]*8))
    for k,w in (("hold",.25),("hold5",.05),("hold10",.1)):
        a = passive(data,k,scale=0)
        assert a["exposure"][1]==CAPITAL*w
        assert a["exposure"][-1]==0
    data.iloc[-1,2]=200
    dca = passive(data,"dca",scale=0)
    assert dca["exposure"][1]==1250
    assert dca["curve"][-1]==12500
    data.iloc[2,0]=120
    signals = [np.nan,1,0,1,1,1,1,1]
    trend = passive(data,"trend",signals,scale=0)
    assert trend["exposure"][1:5]==[0,2500,0,2625]


def test_partial_window_attribution_matches_trade_and_stop_residual():
    opens = {"A":np.array([100.,100.,100.,90.,110.]),"B":np.full(5,100.)}
    budget = 100*(1+FEE)*(1+SLIP)
    proceeds = 95*(1-FEE)*(1-SLIP)
    trade = dict(symbol="A",t=MINUTE,exit=2*MINUTE,entry=100.,sale=95.,why="stop",
                 budget=budget,cost=budget-proceeds-5,pnl=proceeds-budget)
    detail = attribution([trade],opens,0)
    a = detail["parts"]
    assert a["market"]==pytest.approx(50*2/3*.05)
    assert a["market"]+a["timing"]==pytest.approx(-2.5)
    assert a["selection"]==pytest.approx(-2.5)
    assert a["execution"]==pytest.approx(2.5)
    assert sum(a.values())==pytest.approx(trade["pnl"]/2)
    with pytest.raises(ValueError):
        attribution([dict(trade,entry=50)],opens,0)


def test_all_42_comparisons_matter():
    def panel():
        return dict(scores={m:dict(net=float(m in BOTS)) for m in (*BOTS,*CONTROLS)},
                    bounds={m:{k:.1 for k in CONTROLS} for m in BOTS})
    data = {"first":panel(),"second":panel()}
    assert all(verdict(data).values())
    data["first"]["bounds"]["walk"]["hold5"]=0
    data["second"]["scores"]["fixed"]["net"]=0
    assert verdict(data)==dict(original=True,fixed=False,walk=False)
