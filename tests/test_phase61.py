import numpy as np
import pandas as pd
from server.phase61 import CAL, TEST, END, split, study, FEATURES, HOLD, MINUTE


def test_split_purge_and_sparse_fallback():
    times = np.array([CAL-2*HOLD*MINUTE,CAL,TEST-1,TEST,END-1])
    x = pd.DataFrame(dict(anchor=times,entry=times,win=0,net=-.01))
    a,b,c = split(x)
    assert a.empty and b.entry.tolist()==[CAL] and c.entry.tolist()==[TEST]
    assert study(x)["model"] is None


def test_holdout_cannot_change_model_or_calibration():
    t = np.repeat([CAL-1000000000,CAL,TEST],120)
    x = pd.DataFrame({k:np.arange(len(t))%7 for k in FEATURES})
    x = x.assign(anchor=t,entry=t,win=np.arange(len(t))%2,net=-.01)
    m = study(x)["model"]
    x.loc[x.entry>=TEST,["win","net","rsi"]] = [1,.05,200]
    changed = study(x)["model"]
    assert m["weights"] == changed["weights"]
    assert m["intercept"] == changed["intercept"]
