import numpy as np
import pandas as pd

from server import phase68 as study


def test_volatility_only_changes_weights_and_uses_closed_days():
    close = pd.DataFrame({study.BTC: np.arange(1., 101.)+100,
                          study.ETH: [100., 200.]*50})
    dates = close.index[52:]
    result = study.allocations(close, dates)
    assert result["adaptive"][52] == {study.BTC: .1875, study.ETH: .0625}
    close.loc[51:, study.BTC] = 1.
    changed = study.allocations(close, dates)
    assert changed["adaptive"][52] == result["adaptive"][52]
    assert not changed["adaptive"][66]
    for t, weights in changed["adaptive"].items():
        assert sum(weights.values()) == sum(changed["matched"][t].values())


def test_equal_volatility_reproduces_matched_portfolio():
    idx = pd.RangeIndex(1609459200000, 1609459200000+1100*study.base.DAY, study.base.DAY)
    prices = np.arange(1., len(idx)+1)
    frames = {s: pd.DataFrame({"open": prices, "close": prices}, index=idx) for s in study.PAIR}
    p = study.prior.panel(frames, "dev", strategy="adaptive",
                          allocate=study.allocations, controls=study.CONTROLS)
    assert p["rows"]["adaptive"] == p["rows"]["matched"]
    assert p["edges"]["matched"] == 0
    assert "returns" in p["failed"] and "evidence" in p["failed"]
