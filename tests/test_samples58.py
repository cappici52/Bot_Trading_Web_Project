import pandas as pd
import numpy as np
import pytest
from server.samples58 import DAY, FEATURES, features, dataset


def test_future_shift_and_falling():
    close = np.arange(100., 75., -1)
    x = pd.DataFrame(dict(close=close, high=close+2, low=close-1), index=np.arange(-16,9)*DAY)
    before = features(x, x, 0)
    assert before["falling"] == 1 and before["location"] == pytest.approx(1/3)
    assert tuple(before) == FEATURES
    x.loc[-DAY:] *= 100
    assert features(x, x, 0) == before
    x.loc[-2*DAY, "close"] += 1
    assert not features(x, x, 0)["falling"]


def test_embargo():
    groups = {k: [dict(observed=i*15*DAY, exit=(i*15+8)*DAY)]
              for i,k in enumerate(("early","screen","check"))}
    assert dataset(groups)["periods"] == groups
    groups["check"][0]["observed"] -= 1
    with pytest.raises(ValueError):
        dataset(groups)
