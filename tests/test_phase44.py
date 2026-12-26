import pandas as pd
import numpy as np
from server.phase44 import timing,DAY,BTC,COST


def test_symmetric_windows_and_missing_edges():
    x = pd.DataFrame({BTC:100.,"X":[80,100,120,101,101,101,101,110,100,90]},
                     index=np.arange(10)*DAY)
    e = dict(at=DAY,state="alts",weights={"X":1.})
    report = timing(x,[e,dict(e,at=0),dict(e,at=DAY*2)])
    assert report["n"]==1
    assert report["better"]==dict(btc=0,sooner=1,delay=0,early=1,late=0)
    assert np.isclose(report["means"]["base"],(1-COST)/(1+COST)-1)
    assert timing(x,[dict(e,state="down")])["means"] is None
