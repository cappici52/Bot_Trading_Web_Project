import pandas as pd
import numpy as np

from server.horizon_clock import timing, HOUR


def test_matched_clocks_no_missing_days_or_future_btc():
    index = np.arange(126*24)*HOUR
    bars = pd.DataFrame(dict(btc=np.arange(len(index))+1,a=100.,b=100.,c=100.),index=index)
    assert timing(bars)["difference"]==0
    assert timing(bars.drop(index[100])) is None
    bars.iloc[-19,1:] = 101
    assert timing(bars)["difference"]>0
    original = timing(bars)
    bars.iloc[-1,:] = 5
    assert timing(bars)==original
