import pandas as pd
import numpy as np
from server.regime22 import regimes,HOUR


def test_next_open_and_gap_warmup():
    p = np.arange(401)+1.
    b = pd.DataFrame(dict(close=p,high=p+1,low=p-1,volume=p),index=np.arange(len(p))*HOUR)
    a = regimes(b)
    assert a.loc[200*HOUR,"state"]=="up"
    b.iloc[200:]*=2
    pd.testing.assert_series_equal(regimes(b).loc[200*HOUR],a.loc[200*HOUR])
    assert regimes(b.drop(200*HOUR)).loc[202*HOUR,"state"]=="unknown"
