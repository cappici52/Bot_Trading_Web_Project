import pandas as pd
from server.capture22 import capture,STEP


def test_no_gap_or_partial_credit():
    b = pd.DataFrame(dict(close=[1,2,2,1,100]),index=[i*STEP for i in [0,1,2,3,5]])
    r = capture(pd.DataFrame([dict(at=2*STEP,exit=5*STEP)]),b)
    assert r["gaps"]==1 and r["upsideFlat"]==1 and r["downsideFlat"]==0
