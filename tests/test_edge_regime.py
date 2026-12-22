import numpy as np
import pandas as pd
from server.edge_regime import filtered,RULES


def test_no_partial_parent_or_forward_fill():
    def bars(step):
        i=np.arange(500)
        c=100+i*.02+np.sin(i)
        return pd.DataFrame(dict(open=c,low=c-1,high=c+1,close=c,volume=5),index=i*step)
    b=bars(60000)
    h=bars(300000)
    def run():
        return filtered({"s":b},{"s":h},"A",20)["s"]
    before=run()
    h.iloc[60:,3]*=.5
    pd.testing.assert_frame_equal(before.iloc[:304],run().iloc[:304])
    h.drop(index=300000*59,inplace=True)
    after=run()
    assert after.state.iloc[299]=="missing"
    assert not after.iloc[299:304][list(RULES)].any().any()
    assert not after.loc[after.state.isin(["down","shock"]),list(RULES)].any().any()
