import pandas as pd
import numpy as np
import pytest
from server.barrier26 import barriers,features,DAY,FEATURES,sample


def test_path():
    assert barriers([(100,150,70,100)],.1)[0]==pytest.approx(-.15)
    assert barriers([(100,125,90,120),(80,120,75,100)],.1)[2]=="gap"
    assert barriers([(100,125,90,120),(110,120,90,100)],.1)[2]=="trail"
    assert barriers([(100,135,99,100)],.1)[2]=="target"


def test_asof():
    v = np.arange(110)+100.
    x = pd.DataFrame(dict(open=v,high=v+1,low=v-1,close=v,volume=6e6,buy=4e6),index=np.arange(110)*DAY)
    a = features(x)
    x.loc[70*DAY:,"close"] *= .99
    pd.testing.assert_frame_equal(a[FEATURES].iloc[:70],features(x)[FEATURES].iloc[:70])
    assert a.week.iloc[67]==a.week.iloc[68]
    y = sample(x.drop(index=60*DAY),"BTCUSDT")
    assert not ((y.entry<=60*DAY)&(y.end>60*DAY)).any()
