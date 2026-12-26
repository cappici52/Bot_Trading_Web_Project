import numpy as np
import pandas as pd
from server.phase40 import ledger, intervals, WEEK, TEST, HOUR, STAKE, COST, summary, SYMBOLS


def test_entry_mark_exit_and_same_bar_accounting():
    frame = pd.DataFrame(dict(close=[101.,99.,103.,106.]),index=np.arange(4)*HOUR+TEST)
    trades = [(0,100.,2.,{"test":(2,102.,"target")}),(3,106.,1.,{"test":(3,100.,"stop")})]
    curve,net,fees,_,_ = ledger(frame,trades,"test")
    assert np.allclose(curve-STAKE,[2-200*COST,-2-200*COST,4-404*COST,-2-610*COST])
    assert np.isclose(sum(net)+sum(fees),-2.)


def test_cluster_resampling_and_minimum():
    times = TEST+np.arange(100)*WEEK
    values = np.ones((100,2))
    values[:,1] = -2.
    assert intervals(times,values)==[[1.,1.],[-2.,-2.]]
    assert intervals(times[:49],values[:49]) is None
    assert intervals([TEST]*100,values) is None


def test_matched_four_arms_including_empty():
    x = pd.DataFrame(dict(open=[100.,101.],close=[100.,99.],high=[101.,102.],low=[99.,98.],
                          gap=False,desk=True,atr=1.),index=[TEST,TEST+HOUR])
    markets = dict.fromkeys(SYMBOLS,x)
    result = summary(markets,"desk")
    assert [r["count"] for r in result["rows"]]==[4]*4
    assert all(r["stress"]<r["net"] for r in result["rows"])
    x["desk"] = False
    result = summary(markets,"desk")
    assert result["ci"] is None and result["delta"] is None
    assert all(r["mean"] is None for r in result["rows"])
