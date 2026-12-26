import pandas as pd
import numpy as np
import pytest
from server.exposure29 import move,policy,DAY


def test_crash_and_lag():
    close = pd.Series(100.+np.arange(260),index=np.arange(260)*DAY)
    dates = pd.Index([230*DAY,237*DAY])
    expected = policy(close,dates)
    assert expected.staged.tolist()==[.25,.5]
    assert expected.confirmed.all()
    close.loc[236*DAY:] *= .5
    pd.testing.assert_frame_equal(policy(close,dates),expected)
    close.loc[235*DAY] *= .5
    assert policy(close,dates).staged.iloc[-1]==0
    with pytest.raises(ValueError):
        policy(close.drop(3*DAY),dates)
    assert move(1,.15)==.75 and move(1,0)==0
