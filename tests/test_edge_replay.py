import numpy as np
import pandas as pd
import pytest
from server.edge_replay import replay, sizing, floor_price, BREAKEVEN
from server.horizons import STYLES


def test_break_even_and_partial_scale():
    style=STYLES["A"]
    t=np.arange(60)*style.step
    b=pd.DataFrame(dict(open=100.,low=100.,high=104.),index=t)
    x=pd.DataFrame(dict(atr=.00225,state="up",rule=True),index=t)
    def run(policy):
        return replay(b,x,style,"rule",policy,0,t[-1])
    fixed,staged=run("fixed"),run("staged")
    assert fixed.iloc[0].net==pytest.approx(staged.iloc[0].net)
    assert (fixed.stress<fixed.net).all()
    assert floor_price(100,.01,101,"staged")==pytest.approx(100*BREAKEVEN)
    assert sizing(style,.00225,True,"atr")[1]==.075
    b.iloc[1,1]=95.
    assert run("fixed").iloc[0].reason=="stop"
    assert replay(b,x,style,"rule","fixed",0,t[-1],True).empty
