import numpy as np
import pandas as pd
import pytest
from server.learning55 import DAY,FEATURES,examples,period,reliability,select_threshold
from server.archive55 import DEV,TEST


def bars():
    prices = 200-np.arange(40,dtype=float)
    prices[30] += 2
    return pd.DataFrame(dict(open=prices,close=prices,high=prices+1,low=prices-1,
                             volume=10,buy=6),index=np.arange(40)*DAY)


def test_future_cannot_change_inputs_or_signal():
    x = bars()
    a = examples("TEST",x)
    assert list(a.entry)==[32*DAY]
    x.loc[33*DAY,["open","high","close"]] = 300
    b = examples("TEST",x)
    assert a.win.iloc[0]==0 and b.win.iloc[0]==1
    assert a[FEATURES].iloc[0].equals(b[FEATURES].iloc[0])
    assert examples("TEST",bars().drop(13*DAY)).empty
    assert period(a,0,34*DAY).empty
    assert len(period(a,0,35*DAY))==1
    assert len(set(DEV+TEST))==48 and not set(DEV)&set(TEST)


def test_calibration_counts_and_threshold_denominator():
    r = reliability(np.array([0,1,1]),np.array([0.,1.,1.]))
    assert r["brier"]==r["ece"]==0 and sum(x["n"] for x in r["bins"])==3
    v = pd.DataFrame(dict(fee=[.01]*100+[-.02]*50))
    p = np.array([.51]*100+[.46]*50)
    assert select_threshold(v,p)==.5
    with pytest.raises(ValueError):
        select_threshold(v,p*0)
