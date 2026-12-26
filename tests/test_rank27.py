import numpy as np
import pandas as pd
from server.rank27 import signals,targets,information,funding_signal,DAY


def test_causality():
    t = pd.Index(np.arange(50)*DAY)
    d = pd.DataFrame({str(i):np.arange(50)+i+1. for i in range(5)},index=t)
    vol = d*2e6
    a,b = signals(d,vol,vol*.6,t[-1:])
    d.iloc[-2:] *= 10
    c,_ = signals(d,vol,vol*.6,t[-1:])
    pd.testing.assert_frame_equal(a,c)
    w = targets(a,b,None)
    assert w["funding"] is None and w["strength"].iloc[0].sum()==1
    assert information(a,a)["ic"]==1


def test_missing_funding():
    r = pd.Series([.001]*4,index=[0,DAY//3,2*DAY//3,DAY])
    assert funding_signal(r,[DAY*2]).iloc[0]==.001
    assert funding_signal(r.drop(0),[DAY*2]) is None
