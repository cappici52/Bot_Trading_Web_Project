from server.replay29 import audit,episodes,evaluate,DAY
import numpy as np
import pandas as pd


def test_episodes():
    r = episodes([1,1,.7,1,1.1,.9],0)
    assert len(r)==2 and r[0]["recovery"]==2*DAY and r[1]["recovery"] is None


def test_whipsaw_vs_terminal():
    p = np.ones((15,1))
    _,losses = audit(p,np.array([[1.],[0.]]),0)
    assert losses[0]["whip"]
    _,losses = audit(p,np.array([[1.],[1.]]),0)
    assert not losses[0]["whip"]


def test_constant():
    x = pd.DataFrame(dict(open=100.,close=100.),index=np.arange(257)*DAY)
    r = evaluate(x,221*DAY,256*DAY)["rows"]
    assert r["cash"]["dd"]==0 and r["hold"]["total"]<0
    assert r["dynamic"]["states"]["up"]["total"] is None
