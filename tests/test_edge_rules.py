import numpy as np
import pandas as pd

from server.edge_rules import RULES,signals


def candles():
    t=np.arange(350)
    c=100+np.sin(t/5)+t/50
    return pd.DataFrame(dict(open=c,high=c+.1,low=c-.1,close=c,volume=t+1),index=t*60_000)


def test_technical_rules_use_only_past_and_current_close():
    bars=candles()
    x=signals({"one":bars,"two":bars.copy()},20,60000)["one"]
    assert len(RULES)==12 and x.breakout.any()
    bars.iloc[240:]*=3
    future=signals({"one":bars,"two":bars.copy()},20,60000)["one"]
    pd.testing.assert_frame_equal(x.iloc[:240],future.iloc[:240])
    bars.drop(index=bars.index[120],inplace=True)
    after=signals({"one":bars},20,60000)["one"]
    assert not after.iloc[120:158][list(RULES)].any().any()
