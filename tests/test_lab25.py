import pandas as pd
from server.lab25 import evaluate, CUTS, WEEK, TRIALS


def test_gates():
    d = pd.DataFrame([dict(s=s,entry=CUTS[0]+w*WEEK,gross=.02,worst=-.01,trend=True,
                           regime="up",fold=CUTS[min(2,w//13)])
                      for s in ("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT") for w in range(30)])
    assert TRIALS==28 and evaluate(d,"1h","trend")["passed"]
    assert not evaluate(d.iloc[:99],"1h","trend")["passed"]
    d["gross"] = .004
    assert not evaluate(d,"1h","trend")["checks"]["stress"]
    d["trend"] = False
    assert evaluate(d,"1h","trend")["n"]==0
