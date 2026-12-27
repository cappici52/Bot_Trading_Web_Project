import numpy as np
import pandas as pd
import pytest

from server.archive57 import DAY, END, WINDOWS, NEW, DEV, TEST
from server.regimes57 import regimes, compare


def test_regime_uses_sunday_and_inclusive_neutral_band():
    t = np.array([0])
    btc = pd.DataFrame({"close": 100.}, index=np.arange(-30, 10)*DAY)
    btc.loc[-DAY:] = 1000.
    for price, name in [(105,"flat"), (95,"flat"), (106,"up"), (94,"down")]:
        btc.loc[-2*DAY] = price
        flags = regimes(btc, t)
        assert {k for k,v in flags.items() if v[0]} == {"any", name}
    with pytest.raises(ValueError):
        regimes(btc.drop(-14*DAY), t)


def test_matched_benchmark_and_empty_state():
    yes = np.ones((8, 2), bool)
    masks = dict(all=yes, revert=yes, breakout=~yes)
    up = np.arange(8) < 3
    states = dict(any=yes[:, 0], up=up, down=~up, flat=~yes[:, 0])
    x = np.where(up[:, None], .01, -.5)*np.ones_like(yes)
    rows = compare(states, masks, x, x-.001)
    r = rows["up"]
    assert r["base"] == pytest.approx(1.01**3-1)
    assert r["scores"]["revert"]["edge"] == 0
    assert r["scores"]["revert"]["active"] == 3
    assert r["scores"]["breakout"]["perTrade"] is None
    assert "data" in rows["flat"]["scores"]["revert"]["failed"]


def test_disjoint_additions_and_protected_dates():
    assert not set(NEW) & set(DEV+TEST)
    assert len(set(NEW)) == 24
    for _, start, end in WINDOWS.values():
        assert start < end <= END and (end-start)//DAY+71 <= 1000
