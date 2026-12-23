from server.audit26 import align,STEP
import pandas as pd
import numpy as np


def test_no_partial_bar():
    v = np.arange(1200)+1.
    x = pd.DataFrame(dict(open=v,high=v,low=v,close=v,volume=v,buy=v),index=np.arange(len(v))*STEP)
    a = align(x)
    x.loc[960*STEP:,"close"] = 1.
    b = align(x)
    pd.testing.assert_series_equal(a.loc[:960*STEP],b.loc[:960*STEP])
    assert a.loc[960*STEP]==4 and b.iloc[-1]<4
