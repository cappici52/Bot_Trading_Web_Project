import pandas as pd
import pytest
from server.cost19 import costs,outcome
from server.horizons import STYLES


def test_costs_reconcile():
    cfg = STYLES["A"].settings()
    gross = pd.Series([.001,.02,-.01])
    net = outcome(gross,cfg.fee_bps/10000,(cfg.spread_bps/2+cfg.slippage_bps)/10000)
    v = costs(pd.DataFrame(dict(gross=gross,net=net)),STYLES["A"])
    assert v["flips"]==1 and v["stress"]<v["net"]
    assert v["net"]==pytest.approx(v["gross"]-v["fee"]-v["spread"]-v["slippage"])
