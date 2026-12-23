import numpy as np
import pandas as pd
from server.context21 import segments,context
from server.horizons import STYLES


def test_closed_bucket_and_gap():
    c = 100+np.sin(np.arange(501))+.02*np.arange(501)
    b = pd.DataFrame(dict(open=c-.1,high=c+.2,low=c-.2,close=c,volume=1),index=np.arange(501)*60000)
    style = STYLES["A"]
    x = context(b,style)
    assert x.trend.iloc[300]==x.trend.iloc[303]
    b.iloc[304:] *= 2
    pd.testing.assert_frame_equal(x.iloc[:304],context(b,style).iloc[:304])
    assert len(segments(b.drop(60000),style))==2
