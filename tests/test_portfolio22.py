import pandas as pd
import pytest
from server.portfolio22 import sleeve,mix


def test_mix_flat_cash_and_no_overlapping_reuse():
    b = pd.DataFrame(dict(open=[10.,11.,11.],close=[10.,11.,12.]))
    t = pd.DataFrame([dict(at=0,exit=1,net=.09,stress=.08,gross=.1)])
    x = sleeve(b,t)
    cash = sleeve(b,t.iloc[:0])
    assert mix(x,cash).net.iloc[-1]==pytest.approx(1.045)
    assert mix(cash,x).stress.iloc[-1]==pytest.approx(1.024)
    assert sleeve(b,t,.45).net.iloc[-1]==pytest.approx(1+.45*.09)
    with pytest.raises(ValueError):
        sleeve(b,pd.concat([t,t]))
