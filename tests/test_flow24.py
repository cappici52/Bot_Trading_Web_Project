import pandas as pd
import numpy as np
from server.flow24 import features, FIELDS, DAY


def test_future_and_holes():
    t = np.arange(60)*DAY
    x = pd.DataFrame(dict(t=t,s="BTCUSDT",o=10,c=np.arange(60)+10,v=20,b=15)).set_index(["s","t"])
    a = features(x)
    x.iloc[50:,1] *= 2
    b = features(x)
    pd.testing.assert_frame_equal(a.iloc[:50][FIELDS],b.iloc[:50][FIELDS])
    assert a.target.iloc[49] == 5 and b.target.iloc[49] == 11
    c = features(x.drop(index=("BTCUSDT",t[50])))
    assert c.cvd.loc[t[51]] == 10 and pd.isna(c.target.loc[t[49]])
    assert pd.isna(c.pressure.loc[t[51]])
