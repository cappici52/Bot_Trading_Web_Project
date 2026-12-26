import pandas as pd
from server.study31 import CUTS,DAY,replay,COST,lower
import numpy as np


def test_open_cost_and_embargo():
    index = pd.RangeIndex(CUTS[0]-DAY,CUTS[-1],DAY)
    c = pd.DataFrame({"A":100.},index=index)
    x = dict(open=c,high=c,low=c,close=c,volume=c*100000)
    mask = c<0
    mask.iloc[0] = True
    mask.loc[CUTS[1]-2*DAY] = True
    curve,p,folds,cost,trades = replay(x,c*.03,mask,"trend",COST)
    assert len(trades)==1 and trades[0]["start"]==CUTS[0]
    assert trades[0]["end"]==CUTS[0]+13*DAY
    assert np.isclose(curve[-1],10000-cost) and np.isclose(p.sum(),-cost)
    assert folds[1:]==[0.,0.]
    assert lower(np.zeros(100))==0
