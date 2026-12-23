import pandas as pd
import numpy as np
from server.regime23 import classify,segments,HOUR


def test_breadth_and_causal_prefix():
    c = pd.DataFrame({s:100.+np.arange(301) for s in "abc"},index=np.arange(301)*HOUR)
    v = classify(c)
    assert v["mode"].iloc[-1]=="strong" and v["mode"].iloc[198]=="unknown"
    c.iloc[251:] *= .5
    pd.testing.assert_frame_equal(v.iloc[:251],classify(c).iloc[:251])
    assert len(segments(c.drop(HOUR)))==2
