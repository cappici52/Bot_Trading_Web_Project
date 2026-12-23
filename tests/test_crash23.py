import pandas as pd
from server.crash23 import regime


def test_crash_needs_breadth_and_expires():
    c = pd.DataFrame(100.,columns=list("abc"),index=range(260))
    c.loc[210:,"a"]=94
    assert regime(c).iloc[210]["mode"]!="crash"
    c.loc[210:,"b"]=94
    x = regime(c)
    assert x["mode"].eq("crash").sum()==24
    assert x.iloc[233]["mode"]=="crash" and x.iloc[234]["mode"]!="crash"
