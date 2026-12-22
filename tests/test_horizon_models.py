import numpy as np
import pandas as pd
import pytest

from server.horizon_history import validate
from server.horizon_models import features, labels, splits, score
from server.horizons import STYLES


def test_barrier_next_open_and_future_shift():
    style = STYLES["A"]
    t = np.arange(500)
    prices = 100+np.sin(t/20)
    bars = pd.DataFrame(dict(open=prices,close=prices,low=prices-.01,high=prices+.01,volume=t+1),
                        index=t*style.step)
    changed = bars.copy()
    changed.iloc[301:] *= 2
    pd.testing.assert_frame_equal(features(bars,bars,style).iloc[:301],features(changed,changed,style).iloc[:301])
    assert labels(changed,style)[300]==pytest.approx(labels(bars,style)[300])
    assert labels(changed,style)[299] != labels(bars,style)[299]
    for role in "ABCDE":
        style = STYLES[role]
        windows = splits(style)
        from server.horizon_history import sample_count, widths
        assert sample_count(style)-windows[-1][0]==widths(style)[1]
        for a,b in windows[-2:]:
            assert len(range(a,b,style.bars+1))>=19
        for (_,end),(start,_) in zip(windows,windows[1:]):
            assert end-1+style.bars+1<start


def test_history_and_sparse_evidence_fail_closed():
    with pytest.raises(ValueError):
        validate([[1,1,2,1,2,3,59]],0,60,60)
    with pytest.raises(ValueError):
        validate([[0,1,2,1,2,3,59]],0,120,60)
    y = np.ones((100,3))
    assert not score(y,y,.5,STYLES["A"],9)["passed"]
    assert not score(y,y,.5,STYLES["E"],9)["passed"]

def test_no_unclosed_higher_trend_or_stale_signal():
    from server.horizon_scan import signal
    at = 20000*86400000
    row = dict(ema=.01,trend=.02,rsi=65,momentum=.01,volume=2,support=1,resistance=2,atr=.01)
    scan = {r:dict(end=at,rows={"BTCUSDT":row}) for r in STYLES}
    assert signal(scan,"A","BTCUSDT",at)["action"]=="BUY"
    assert signal(scan,"A","BTCUSDT",at,{"imbalance":-1})["action"]=="HOLD"
    assert signal(scan,"A","BTCUSDT",at+60000) is None
    scan["F"]["end"] += 86400000
    assert signal(scan,"D","BTCUSDT",at) is None
