import pandas as pd
from server.core22 import holdings,HOUR,STEP


def test_regime_exit_and_passive_terminal_price():
    b = pd.DataFrame(dict(open=[100]*4+[110],close=120),index=pd.RangeIndex(5)*STEP)
    states = pd.DataFrame(dict(state=["up","range"]),index=[0,HOUR])
    t = holdings("X",b,states)
    assert t.iloc[0].exit==HOUR and .09<t.iloc[0].net<.10
    assert .19<holdings("X",b).iloc[0].net<.2
