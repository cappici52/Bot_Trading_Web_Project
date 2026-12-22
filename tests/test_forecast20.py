import numpy as np
import pandas as pd
from server.forecast20 import FIELDS,forecast,split
from server.horizons import STYLES


def test_future_labels_do_not_change_forecasts():
    t = pd.DataFrame({k:np.arange(201) for k in FIELDS})
    t["gross"] = .004
    t["at"] = np.arange(len(t))*60000
    a,v = split(t,STYLES["A"],150*60000)
    t.loc[134:,"gross"] = 1
    b,_ = split(t,STYLES["A"],150*60000)
    assert a==b and a["n"]==134
    p = forecast(v[FIELDS],a)
    assert (p["net"]>0).all() and (p["stress"]<0).all()
