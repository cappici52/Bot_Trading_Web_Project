import pandas as pd
from server.setups21 import triggers


def test_breakout_cannot_retest_itself():
    b = pd.DataFrame(dict(close=[9.]*20+[12.,11.,11.],high=[10.]*20+[13.,12.,12.],low=8.))
    x = pd.DataFrame(dict(base=True,market=True,confirm=True),index=b.index)
    a = triggers(b,x,1)
    assert a.retest.iloc[-3:].tolist()==[False,True,False]
    x.loc[21,"confirm"]=False
    assert not triggers(b,x,1).retest.any()
