from types import SimpleNamespace

import pytest

from server.archive101 import EXTRA
from server.archive102 import NEW, PLAN, TICKS
from server.live101 import ExtraFeed
from server.live102 import ResearchMarkets
from server.models import ASSETS
from server.phase102 import explain, SPLIT


def test_universe_and_isolation():
    assert len(TICKS)==20 and len(NEW)==14
    assert set(NEW).isdisjoint(set(ASSETS)|set(EXTRA))
    assert len(TICKS)*sum(map(len,PLAN["frames"].values()))==PLAN["family"]==80
    base=SimpleNamespace(production=True,halted=False)
    markets=ResearchMarkets([ExtraFeed(base,None),ExtraFeed(base,None,NEW)])
    rows=markets.assets(100)
    assert len(rows)==17
    assert all(x["research_only"] and x["price"] is None and not x["trade_plan"] for x in rows)
    with pytest.raises(ValueError):
        markets.feeds[1].save_market_bars("Binance","Spot","USDT","BTCUSDT")


def test_change_reconciles_and_excludes_straddling_trade():
    def row(start,net,reason):
        return dict(start=start,end=start+2,net=net,gross=net+.003,hit=3 if net>0 else 0,
                    reason=reason,market="up" if net>0 else "range")
    d=explain([row(SPLIT-2,.03,"tp3"),row(SPLIT-1,.4,"time"),row(SPLIT,-.02,"sl")])
    assert d["crossing"]==1 and d["earlier"]["tp"]==[1,1,1]
    assert d["recent"]["cost"]==pytest.approx(.003)
    for key in ("regimes","exits"):
        assert sum(r["delta"] for r in d[key])==pytest.approx(-.05)
    assert d["ci"]==pytest.approx([-.05,-.05])
