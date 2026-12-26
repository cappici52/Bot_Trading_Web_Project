import numpy as np
import pandas as pd
from server.intraday32 import FIRST,STEP,DAY,closed
from server.signals32 import features,setups,reward


def test_future_shift_and_session_reset():
    idx = pd.RangeIndex(FIRST,FIRST+25*DAY,STEP)
    c = np.sin(np.arange(len(idx))/30)+100
    x = pd.DataFrame(dict(open=c,close=c,high=c+1,low=c-1,volume=1.,buy=.5),index=idx)
    t = FIRST+23*DAY+STEP
    a = features(x,closed(x,60))
    assert a.at[t,"vwap"]==x.at[t-STEP,"close"]
    x.loc[t:] *= 2
    b = features(x,closed(x,60))
    pd.testing.assert_frame_equal(a.loc[:t],b.loc[:t])
    for u,v in zip(setups(a),setups(b)):
        assert u.loc[:t].equals(v.loc[:t])
    assert reward(100,.01)<1.25<reward(100,1)
