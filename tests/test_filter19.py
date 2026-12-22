import numpy as np
import pandas as pd
from server.filter19 import FIELDS,train,STYLES


def test_scaler_and_fit_ignore_validation_and_purge():
    i = np.arange(500)
    t = pd.DataFrame({k:np.sin(i/4) for k in FIELDS})
    t["at"] = t["exit"] = i*60000
    t["net"] = t["stress"] = np.where(i%3,.01,-.02)
    t["symbol"] = "X"
    a = train(t,STYLES["A"])
    t.loc[334:,FIELDS] = 100
    t.loc[334:,"net"] *= -1
    b = train(t,STYLES["A"])
    assert a["train"]==334
    for k in ("center","scale","weights","prior"):
        assert a["model"][k]==b["model"][k]
