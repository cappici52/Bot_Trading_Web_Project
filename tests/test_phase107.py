import numpy as np
import pandas as pd
import pytest

from server.phase107 import correlations, correlated_room, factor, simulate, PLAN, M, DAY


def path(s,at=0):
    return dict(symbol=s,start=at,end=at+2*M,entry=100,stop=90,
                marks=np.array([93.,120.]),net=1.2*factor(-1,1)-factor(1,1),
                double=1.2*factor(-1,2)-factor(1,2))


def test_no_future_correlation_and_missing_is_conservative():
    closes={s:{str(i*DAY):100+i**2 for i in range(63)} for s in "AB"}
    closes["B"][str(61*DAY)]=1
    matrix=correlations(closes)(60*DAY)
    assert matrix.at["A","B"]==pytest.approx(1)
    positions={"A":{"risk":70}}
    assert correlated_room("B",positions,matrix,100)==30
    matrix.at["A","B"]=matrix.at["B","A"]=np.nan
    assert correlated_room("B",positions,matrix,100)==30


def test_neighbourhood_limit_protects_already_open_hub():
    matrix=pd.DataFrame([[1,.8,.8],[.8,1,.5],[.8,.5,1]],index=list("ABC"),columns=list("ABC"))
    assert correlated_room("C",{"A":{"risk":60},"B":{"risk":40}},matrix,100)==0


def test_finite_cash_drawdown_and_overlap():
    r=simulate([path("A"),path("A",M)],None,.01,False)
    assert r["counts"]["overlap"]==1
    assert r["drawdown"]>0 and r["profit"]>0
    units=100/(100*factor(1,1)-90*factor(-1,1))
    assert r["profit"]==pytest.approx(units*100*path("A")["net"])
    assert r["minCash"]==pytest.approx(PLAN["capital"]-units*100*factor(1,1))
    assert simulate([path("A"),path("A",2*M)],None,.01,False)["counts"]["taken"]==2


def test_correlated_entries_shrink_and_cannot_spend_future_profit():
    names=list("ABCDEFGHIJKLMNOP")
    trials=[path(s) for s in names]
    corr=lambda t:pd.DataFrame(1.,index=names,columns=names)
    safe=simulate(trials,corr,.01,True)
    assert safe["peakRisk"]<=PLAN["cluster"]+1e-10
    assert safe["counts"]["taken"]==2
    plain=simulate(trials,corr,.01,False)
    assert 0<=plain["minCash"]<10 and plain["counts"]["skipped"]>0
    for row in trials:
        row["net"]=-.01
    assert simulate(trials,corr,.01,False)["minCash"]==plain["minCash"]
