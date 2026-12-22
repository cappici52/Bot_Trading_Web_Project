import pandas as pd
from server.scenarios20 import scenarios,after


def test_monotone_fixed_path():
    g = pd.Series([.0025,.01,-.005])
    r = scenarios(pd.DataFrame(dict(gross=g,net=after(g,10,4,3))))
    values = [v["mean"] for v in r.values()]
    assert values==sorted(values,reverse=True)
    assert r["fees"]["flips"]==0 and r["base"]["flips"]==1
