import pandas as pd
import numpy as np
from server.signals25 import signals,examples,STEP,FIELDS,RULES


def test_no_future_levels():
    v = np.arange(1,90,dtype=float)
    x = pd.DataFrame(dict(open=v,high=v+.3,low=v-.5,close=v,volume=10,buy=6),index=np.arange(len(v))*STEP)
    a = examples(x,1,"X")
    assert a.iloc[0].gross==36/33-1
    assert signals(x).iloc[31].resistance==32/31.3-1
    x.iloc[32:,3] *= 2
    b = examples(x,1,"X")
    cols = FIELDS+list(RULES)
    pd.testing.assert_frame_equal(a[cols].head(1),b[cols].head(1))
    assert a.iloc[0].gross!=b.iloc[0].gross
