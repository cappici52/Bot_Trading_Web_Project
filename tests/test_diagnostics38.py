import pandas as pd
from server.contract38 import HOUR
from server.diagnostics38 import describe


def test_future_diagnostics_ignore_gaps_and_include_cost():
    x = pd.DataFrame({"open":[10,11,12,13,14,15,16]},
                     index=[0, HOUR, 7*HOUR, 8*HOUR, 9*HOUR, 10*HOUR, 11*HOUR])
    trade = dict(reason="reversal",symbol="X",net=-.1,costs=.2,price=10,i=0,best=.1,worst=-.2)
    report = describe({"X":(x,None)}, [trade])
    assert report["reasons"]["reversal"]["erased"] == 1
    assert report["after"][1]["higher"] == 1 and report["after"][6]["mean"] is None
    assert describe({}, [])["best"] is None
