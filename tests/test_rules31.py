import numpy as np
import pandas as pd
from server.rules31 import signals,size,exit_price


def test_future_cannot_change_setup():
    c = pd.DataFrame({"a":100+np.sin(np.arange(120))})
    x = dict(close=c,high=c+1,low=c-1,volume=c*100000)
    a,s = signals(x)
    for frame in x.values():
        frame.iloc[80:] *= 5
    b,t = signals(x)
    assert a[:80].equals(b[:80])
    assert all(s[k][:80].equals(t[k][:80]) for k in s)


def test_levels():
    p = size(100,4,10000,10000)
    assert p["risk"]<=100 and p["units"]*100.15<=2500
    assert exit_price(p,100,120,90,110,1,2)==(94,"stop")
    assert exit_price(p,80,120,80,100,1,2)==(80,"gap")
    assert exit_price(p,100,102,98,101,2,2)==(101,"timeout")
    assert size(1,1,100,100) is None
