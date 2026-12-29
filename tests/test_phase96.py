import numpy as np
import pandas as pd
import pytest

from server.phase96 import (BASE, CAPITAL, DAY, HOUR, MINUTE, MODEL, RELATIVE, SWING,
                            Signal, book, interval, state_at)


def test_btc_regime_uses_only_closed_hours_with_delay():
    cut = 25*HOUR
    btc = pd.DataFrame({"close":np.linspace(100,104,26*60)},index=pd.RangeIndex(0,26*HOUR,MINUTE))
    entry = cut+22*MINUTE
    assert state_at(btc,entry)=="strong"
    btc.loc[cut:,"close"] = 1.
    assert state_at(btc,entry)=="strong"
    assert state_at(btc,cut+HOUR)=="strong"
    assert state_at(btc,cut+HOUR+MINUTE)=="volatile"
    with pytest.raises(ValueError):
        state_at(btc.drop(0),entry)


def signal(rule,state,t=0,s="BTC",n=1,sale=101.,scheduled=False):
    return Signal(t,s,state,rule,np.full((n,4),100.),sale,25 if rule==RELATIVE else .25,scheduled)


@pytest.mark.parametrize("state,selected",[("strong",SWING),("up",BASE),("range",RELATIVE),
                                            ("down",None),("volatile",None)])
def test_regime_chooses_at_most_one_method(state,selected):
    rows = [signal(k,state,sale=110 if k==selected else 90) for k in (SWING,BASE,RELATIVE)]
    x,_ = book(rows,0,DAY,1,MODEL)
    assert x["buys"]==int(selected is not None)
    assert (x["net"]>0)==bool(selected)
    assert x["states"][state]["pnl"]==pytest.approx(x["final"]-CAPITAL)


def test_regime_switch_preserves_existing_exit_and_no_intrabar_reuse():
    rows = [signal(SWING,"strong",n=3,sale=95),signal(RELATIVE,"range",t=2*MINUTE)]
    x,_ = book(rows,0,DAY,1,MODEL)
    assert x["buys"]==1 and x["net"]<0 and x["blocked"]["overlap"]==1
    rows[0] = signal(SWING,"strong",n=3,sale=95,scheduled=True)
    y,_ = book(rows,0,DAY,1,MODEL)
    assert y["buys"]==2 and y["states"]["range"]["count"]==1


def test_shared_equity_and_cash_limit():
    rows = [signal(SWING,"strong",s=str(i),sale=100.) for i in range(5)]
    x,_ = book(rows,0,DAY,1,MODEL)
    assert x["blocked"]["cash"]==1 and x["buys"]==4
    assert x["cost"]==pytest.approx(CAPITAL-x["final"])
    stress,_ = book(rows,0,DAY,2,MODEL)
    assert stress["net"]<x["net"]


def test_paired_bootstrap_never_joins_reset_boundary():
    a = np.exp(np.arange(61)*.0001)
    b = np.ones(61)
    assert interval([(a,b),(b,a)])==pytest.approx([0.,0.],abs=1e-10)
    assert interval([(a,b)])==pytest.approx([1.,1.])
