import pandas as pd
import numpy as np
from server.replay21 import replay


def test_finer_bar_resolves_target_before_stop_and_no_gap_trades():
    step = 60000
    t = np.arange(160)*step
    b = pd.DataFrame(dict(open=100.,high=100.,low=100.,close=100.),index=t)
    b.loc[t[5],"high"]=103
    b.loc[t[6],"low"]=97
    x = pd.DataFrame(dict(base=[True],sell=False),index=[0])
    def run():
        return replay({"X":x},{"X":b},"B","base",0,160*step)
    v = run()
    assert v.iloc[0].reason=="target" and v.iloc[0]["at"]==5*step
    assert v.iloc[0].stress<v.iloc[0].net
    b = b.drop(t[6])
    assert run().empty
