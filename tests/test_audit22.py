import pandas as pd
import pytest
from server.audit22 import audit


def test_post_exit_high_ignored():
    bars = pd.DataFrame(dict(open=[100.,105.],high=[110.,500.]))
    t = pd.DataFrame([dict(symbol="X",at=0,exit=1,reason="trail",net=.047,gross=.05)])
    a = audit(t,{"X":bars})
    assert a["total"]["giveback"]==pytest.approx(.05)
    assert a["exits"]["trail"]["win"]==1
