import pandas as pd
import numpy as np
from server.selection41 import signals, schedule, FIRST, END, choose, BTC


def test_two_day_lag_and_btc_filter():
    c = pd.DataFrame({BTC:np.arange(300)+100., "strong":np.arange(300)+10.,
                      "slow":np.arange(300)+200., "thin":np.arange(300)+1.})
    v = c*0+2e6
    v["thin"] = 100
    before, gate = signals(c,v)
    assert list(before.iloc[250].dropna().index)==["strong"] and gate.iloc[250]
    c.iloc[249:] = 1.
    after, changed = signals(c,v)
    assert before.iloc[:251].equals(after.iloc[:251]) and changed.iloc[250]
    assert not changed.iloc[251] and after.iloc[251].isna().all()


def test_calendar_and_buffer_only_keep_eligible():
    for mode in ("monthly","weekly"):
        dates = schedule(mode)
        assert dates[0]==FIRST and dates[-1]<END
    assert len(schedule("monthly"))==31
    assert choose(list("ABCDEF"),["C","F"],2,True)==["C","A"]
    assert choose(list("ABC"),["C"],1,False)==["A"]
    assert choose([],["A"],1,True)==[]
