import numpy as np
import pandas as pd
from server.five39 import simulate, STEP, DAY

RULES = dict(roi={"0":.04,"60":.01},stop=-.10,profitOnly=True)


def run(n,changes,rules=RULES,exit_at=None):
    x = pd.DataFrame(dict(open=100.,high=100.,low=100.,close=100.),
                     index=pd.RangeIndex(DAY-n*STEP,DAY,STEP))
    for i,k,v in changes:
        x.iloc[i,x.columns.get_loc(k)] = v
    signals = np.zeros(n)
    signals[0] = 1
    if exit_at:
        signals[exit_at] = -1
    return simulate(x, signals, rules,.0015,1000)


def test_declining_roi_and_stop_priority():
    assert run(12,[(11,"high",102)])["reasons"] == {"end":1}
    r = run(13,[(12,"high",102)])
    assert r["reasons"] == {"roi":1} and np.isclose(r["curve"][-1],1010)
    assert run(1,[(0,"high",110),(0,"low",88)])["reasons"] == {"stop":1}


def test_exit_profit_only_and_gap_open():
    assert run(2,[],exit_at=1)["reasons"] == {"end":1}
    assert run(2,[],dict(RULES,profitOnly=False),1)["reasons"] == {"signal":1}
    r = run(2,[(1,"open",75),(1,"low",70)])
    assert np.isclose(r["curve"][-1],750*.9985/1.0015)
    assert run(2,[(1,"low",50)],None)["reasons"] == {"end":1}
