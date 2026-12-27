import numpy as np
import pandas as pd
import pytest

from server import phase67 as s


def test_closed_only_and_equal_exposure():
    close = pd.DataFrame({s.BTC: np.arange(100., 200.), s.ETH: np.arange(1., 101.)})
    dates = close.index[52:]
    plans = s.allocations(close, dates)
    assert plans["rotation"][52] == {s.ETH: .25}
    close.loc[51:, s.BTC] = 1.
    changed = s.allocations(close, dates)
    assert changed["rotation"][52] == plans["rotation"][52]
    assert not changed["rotation"][66]
    for t, weights in changed["rotation"].items():
        assert sum(weights.values()) == sum(changed["matched"][t].values())
        assert changed["constant"][t] == {s.BTC: .125, s.ETH: .125}


def test_ties_and_cash():
    close = pd.DataFrame({k: np.arange(1., 101.) for k in s.PAIR})
    dates = close.index[52:]
    assert s.allocations(close, dates)["rotation"][52] == {s.BTC: .25}
    close.loc[20:] = 21.
    assert not s.allocations(close, dates)["rotation"][52]


def test_incomplete_history_and_no_false_pass():
    start = int(pd.Timestamp("2021-01-01", tz="UTC").timestamp()*1000)
    idx = pd.RangeIndex(start, start+1100*s.base.DAY, s.base.DAY)
    frames = {k: pd.DataFrame({"open": 1., "close": 1.}, index=idx) for k in s.PAIR}
    report = s.panel(frames, "dev")
    assert "evidence" in report["failed"] and "returns" in report["failed"]
    assert report["rows"]["rotation"]["fees"] == 0
    frames[s.ETH] = frames[s.ETH].drop(idx[150])
    with pytest.raises(ValueError):
        s.panel(frames, "dev")
