import numpy as np
import pandas as pd
from server.allocation39 import DAY, FIRST, decisions, replay, verdict


def test_closed_daily_signals_and_future_shift():
    n = 260
    c = pd.Series(np.arange(n)+1.,index=pd.RangeIndex(FIRST,FIRST+n*DAY,DAY))
    alt = c.copy()
    alt.iloc[220:] /= 10
    a,b = decisions(c),decisions(alt)
    assert a.iloc[:221].equals(b.iloc[:221])
    assert b.channel.iloc[221] == 0 and a.channel.iloc[221] == 1
    assert set(pd.to_datetime(a.ladder.dropna().index,unit="ms").weekday)=={0}


def test_costs_next_open_and_cash():
    x = pd.DataFrame(dict(open=[100.,120.,80.],close=[110.,90.,50.]))
    a = replay(x,[1.,0.,np.nan],.0015,2500)
    assert np.isclose(a["curve"][-1],2500*1.2*.9985/1.0015)
    assert a["buys"] == a["sells"] == 1 and not a["invested"][-1]
    assert replay(x,[0.,0.,0.],.0015,2500)["costs"] == 0
    assert np.isclose(replay(x,[.5,np.nan,np.nan],0,2500)["curve"][-1],1875)


def test_stress_can_disqualify_candidate():
    ref = dict(net=.2,stress=.19,dd=.4)
    row = dict(key="trend",net=.18,stress=.16,dd=.3)
    assert verdict(row,ref) == "defensive"
    assert verdict(dict(row,stress=.1),ref) == "below"
    assert verdict(dict(row,net=.3,stress=.25),ref) == "ahead"
