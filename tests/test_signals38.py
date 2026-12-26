import numpy as np
import pandas as pd
from server.contract38 import HOUR, TEST
from server.signals38 import learning, train_set


def test_purge_and_future_shift():
    index = pd.RangeIndex(TEST-100*HOUR, TEST+10*HOUR, HOUR)
    x = pd.DataFrame({k: np.arange(len(index))+1. for k in ("open","high","low","close","volume")}, index=index)
    future = x.copy()
    future.loc[TEST:] *= .05
    a, y = train_set(x)
    b, z = train_set(future)
    assert a.equals(b) and y.equals(z) and a.index[-1] == TEST-8*HOUR
    assert learning(x).loc[:TEST-HOUR].equals(learning(future).loc[:TEST-HOUR])
    x.loc[TEST-1*HOUR, "open"] = 1.
    assert not train_set(x)[1].iloc[-1]
