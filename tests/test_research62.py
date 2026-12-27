import pandas as pd
import pytest
from server.research62 import reversal, mean_net, allowed, summary


def test_reversal_both_directions_and_future_shift():
    b = pd.DataFrame(dict(close=[100.]*19+[80.,120.,100.],atr=2.))
    r = reversal(b,.01)
    assert r.sign.iloc[19:21].tolist()==[1,-1]
    assert r.target.iloc[19]==99
    b.loc[20:, "close"]=1.
    assert reversal(b,.01).iloc[:20].equals(r.iloc[:20])
    assert not allowed(100,1,.2,102)
    assert not allowed(100,-1,2,99.9)


def test_costs_and_collision():
    for sign in (-1,1):
        assert mean_net([[110,90,100]],100,sign,2,100+3*sign)<-.02
        assert mean_net([[100,100,100]],100,sign,2,100+3*sign)==pytest.approx(-.003)
    assert summary([])["mean"] is None
    assert summary([0,.01,-.02])["wins"]==1
