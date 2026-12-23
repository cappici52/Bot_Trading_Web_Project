import pandas as pd
import pytest
from server.rebalance23 import simulate,HOUR


def test_cash_reconciliation_and_crash_override():
    o = pd.DataFrame({"a":[100.,101.,101.,101.]},index=pd.RangeIndex(4)*HOUR)
    w = o*0+.8
    state = pd.Series("up",index=o.index)
    hold = simulate(o,o,w,state,hold=True)
    assert hold.net.iloc[-1]==pytest.approx(.2+.8*1.01*.999*.9995/1.001/1.0005)
    w.iloc[2:]=0
    state.iloc[2:]="crash"
    x = simulate(o,o,w,state)
    assert x.turnover.iloc[1]==0 and x.exposure.iloc[2]==0
    assert x.net.iloc[-1]==pytest.approx(1+.008-x.paid.sum())
