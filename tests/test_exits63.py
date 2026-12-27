import numpy as np
import pandas as pd
import pytest
from server.exits63 import signals, regimes, outcomes, resolve, STEP, WIDTH
from server.archive63 import TEST, DEV, END, SPLIT, RULES


def test_closed_signal_and_regime_do_not_see_future():
    t = 100*WIDTH
    idx = np.arange(102*16)*STEP
    x = pd.DataFrame(dict(open=100.,high=101.,low=99.,close=100.),index=idx)
    x.loc[t-STEP,["low","close"]] = 90.
    first = signals(x)
    assert first.loc[t,"buy"] and regimes(first).at[t]=="down"
    x.loc[t:] *= 10
    changed = signals(x)
    pd.testing.assert_frame_equal(first.loc[:t],changed.loc[:t])
    assert regimes(changed).at[t]=="down"
    assert not set(TEST)&set(DEV) and SPLIT<END


def test_stop_priority_gap_and_stress():
    assert resolve([[100,106,97,102]],98,104)==(98,"stop")
    assert resolve([[95,100,90,95]],98,104)==(95,"stop")
    assert resolve([[100,101,99,100]],98,104)==(100,"timeout")
    result = outcomes(np.array([[100,105,99,100]]),2,103)
    assert set(result)==set(RULES)
    assert result["mean1"]["normal"]==pytest.approx(.03-2.03*.0015)
    assert result["two1"]["reason"]=="target"
    assert result["two15"]["reason"]=="timeout"
    assert all(r["stress"]<r["normal"] for r in result.values())
    assert not outcomes(np.array([[100,105,99,100]]),.2,103)
