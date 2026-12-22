import pandas as pd
from server.hours19 import hours


def test_thin_and_consistency():
    t = pd.DataFrame([dict(at=i,exit=i,symbol="BTC",net=.02,stress=.01,hour=7) for i in range(80)])
    r = hours(t)
    assert len(r)==24 and r[7]["state"]=="positive" and r[8]["mean"] is None
    t.loc[50:,"stress"]=-.1
    assert hours(t)[7]["state"]=="mixed"
    assert hours(t[:40])[7]["state"]=="thin"
