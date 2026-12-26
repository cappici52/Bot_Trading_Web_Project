import pandas as pd
import numpy as np
from server.study28 import decisions,DAY,BEGIN,STOP
from server.history28 import WARM


def test_saturday_only():
    x = pd.Series(np.arange(300)+100.,index=np.arange(300)*DAY)
    t = pd.Index([250*DAY])
    old = decisions(x,t)
    x.loc[249*DAY:] = 1.
    pd.testing.assert_frame_equal(old,decisions(x,t))
    x.loc[248*DAY] = 1.
    assert not decisions(x,t).trend.iloc[0]
    assert BEGIN-WARM>=221*DAY and (STOP-BEGIN)%(7*DAY)==0
