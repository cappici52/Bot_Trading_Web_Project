import pandas as pd
import numpy as np
from server.study23 import HOUR,decisions,monte


def test_lag_and_gap():
    i = np.arange(400)
    c = pd.DataFrame({s:i+10. for s in "abc"},index=i*HOUR)
    x = decisions(c)
    assert x["mode"].iloc[300]=="strong"
    c.iloc[300:]*=.4
    y = decisions(c)
    pd.testing.assert_frame_equal(x.iloc[:301],y.iloc[:301])
    assert y["mode"].iloc[301]=="crash"
    assert decisions(c.drop(300*HOUR)).loc[301*HOUR,"mode"]=="unknown"


def test_paired_weekly():
    r = np.arange(100)/10000
    assert monte(r,r)["beat"]==0 and monte(r,r)==monte(r,r)
