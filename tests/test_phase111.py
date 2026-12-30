import numpy as np
import pandas as pd
import pytest

from server.inputs111 import candle, M
from server.phase111 import context, screen, drawdown, select, DAY


def test_closed_candles_only_and_missing_minutes():
    frame = pd.DataFrame(dict(open=1., high=3., low=.5, close=2., volume=1.),
                         index=np.arange(1448)*M)
    at = 1445*M
    original = candle(frame, at)
    assert original["volume"] == pytest.approx(1.)
    frame.loc[at:, :] = 500
    assert candle(frame, at) == original
    assert candle(frame.drop(at-M), at) is None


def test_closed_daily_context():
    x = pd.Series(np.arange(1., 51.))
    expected = context(x, x).loc[30]
    x.loc[31:] = 1e6
    pd.testing.assert_series_equal(context(x, x).loc[30], expected)


def test_training_only_scaler_and_cutoff():
    rows = [dict(x=[i], net=i-49.5) for i in range(100)]
    test = [dict(x=[i], net=1.) for i in range(100)]
    threshold, base = screen(rows, test)
    assert threshold == pytest.approx(.55)
    future = [dict(x=r["x"], net=-1.) for r in test] + [dict(x=[1e8], net=-1.)]
    other, shifted = screen(rows, future)
    assert other == threshold
    assert [r["keep"] for r in shifted[:-1]] == [r["keep"] for r in base]
    assert not base[0]["keep"] and base[-1]["keep"]


def test_purge_and_linked_drawdown():
    rows = [dict(kind="retest", market="up", start=i*DAY, end=(i+1)*DAY) for i in range(10)]
    assert select(rows, 0, 0, 10*DAY) == rows[:7]
    assert drawdown([-.1, -.1, .3]) == pytest.approx(.19)
