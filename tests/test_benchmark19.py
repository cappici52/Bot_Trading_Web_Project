import pandas as pd
from server.benchmark19 import compare


def test_filter_before_lockout():
    t = pd.DataFrame(dict(at=[1,2,3],exit=[3,4,5],btc=[-.1,.1,.2],symbol=["ETHUSDT"]*3,
                          net=[-.02,.01,.03],stress=[-.03,.005,.02]))
    a = compare(t)
    assert a["ETHUSDT"]["base"]["mean"]==-.02
    assert a["ETHUSDT"]["positive"]["mean"]==.01
    assert a["SOLUSDT"]["positive"]["mean"] is None
