import pandas as pd
import numpy as np
import pytest
from server.robust22 import robustness,breadth,DAY,HOUR


def test_matched_resampling_and_lagged_votes():
    x = pd.DataFrame(dict(net=np.linspace(1,2,70)),index=np.arange(70)*DAY)
    states = {s:pd.DataFrame(dict(state="up"),index=x.index) for s in "abc"}
    assert breadth(states,pd.Index([0,HOUR])).tolist()==["up","unknown"]
    v = robustness(x,breadth(states,x.index),x)
    assert v["interval"]==[0,0] and v["regimes"]["up"]["net"]==pytest.approx(1)
