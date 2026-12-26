import numpy as np
import pandas as pd
from server.phase41 import targets, replay, guard, DATES, FIRST, MONTHS, CAPITAL


def test_gate_exits_ineligible_holdings():
    order = {1:["A","B"],2:["B","A"],3:["B","A"],4:["C"]}
    gate = pd.Series({1:True,2:True,3:False,4:True})
    assert targets(order,gate,1,"buffer")=={1:(("A",),True),2:(("A",),True),
                                             3:((),False),4:(("C",),True)}
    assert targets(order,gate,1,"trend")[2][0]==("B",)
    assert targets(order,gate,1,"relative")[3][0]==("B",)


def test_cash_fees_and_final_sale():
    prices = np.ones((len(DATES),2))
    plan = {FIRST:(("A",),True)}
    rate = .0015
    r = replay(prices,["A","B"],plan,2,rate)
    assert np.isclose(r["cash"],.5)
    assert np.isclose(r["net"],(1-.5*rate)/(1+.5*rate)-1)
    assert np.isclose(r["cost"],-r["net"]*CAPITAL)
    assert np.isclose(r["months"][-1],CAPITAL-r["cost"])
    assert replay(prices,["A","B"],{},1,rate)["net"]==0


def test_drift_tolerance_and_forced_sales():
    prices = np.ones((len(DATES),2))
    prices[1:,0] = 1.02
    plan = {FIRST:(("A","B"),True),DATES[1]:(("A","B"),True),DATES[2]:((),False)}
    r = replay(prices,["A","B"],plan,2,0,True,True)
    assert r["journal"][1]["traded"]==0 and r["journal"][2]["cash"]==1
    assert np.isclose(r["net"],.01)


def test_adjusted_bound_needs_both_benchmarks():
    def make(g):
        x = (1+g)**np.arange(len(MONTHS))
        return dict(net=x[-1]-1,stress=x[-1]-1,months=x)
    rows = [make(.01),make(.03)]
    guard(rows,[make(0.),make(.02)])
    assert not rows[0]["passes"] and rows[1]["passes"]
