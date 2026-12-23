import pandas as pd
from server.confirm22 import confirmed,HOUR


def test_requires_both_checks():
    i = pd.RangeIndex(24)*HOUR
    b = pd.DataFrame(dict(high=[10]*20+[13]*4,close=[9]*20+[12,10.1,10.9,10.2]),index=i)
    x = pd.DataFrame(dict(retest=True),index=i)
    state = pd.DataFrame(dict(atr=1,volumeRatio=[1]*23+[.5]),index=i+HOUR)
    assert confirmed(b,x,state).iloc[-3:].tolist()==[True,False,False]
