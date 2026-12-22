import numpy as np
import pandas as pd
from server.meta_features import prepared, record_depth
from server.horizons import STYLES


def test_future_and_expired_depth(tmp_path):
    market={}
    for r in "DEF":
        t = np.arange(1000000//STYLES[r].minutes+250)
        c = 100+t*.02+np.sin(t/4)
        market[r] = pd.DataFrame(dict(open=c,high=c+1,low=c-1,close=c,volume=t+1,buy=t/2),
                                 index=t*STYLES[r].step)
    before = prepared(market,market,"E")
    assert before[1].any()
    cut = market["E"].index[230]
    for r,b in market.items():
        b.loc[b.index+STYLES[r].step>cut] *= 2
    after = prepared(market,market,"E")
    assert before[0].iloc[220].notna().all()
    pd.testing.assert_frame_equal(before[0].iloc[:230],after[0].iloc[:230])
    np.testing.assert_array_equal(before[1][:230],after[1][:230])
    p = dict(at=100,expires=200,symbol="BTCUSDT",bid=10,ask=11,depth=-5)
    state = dict(fresh=True,paper_only=True,rows=[dict(role="A",plans=[p])])
    assert record_depth(state,200,tmp_path)==0
    assert record_depth(state,110,tmp_path)==1
    assert record_depth(state,115,tmp_path)==0
