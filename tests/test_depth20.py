from decimal import Decimal as D
from types import SimpleNamespace
import pytest
from server.depth20 import impact,levels
from server.market_data.binance import OrderBook,SOURCE,VENUE
from server.market_data.types import Quote


def test_book_walk_and_eligibility():
    b = OrderBook(dict(lastUpdateId=1,bids=[[99-i,1] for i in range(10)],asks=[[100+i,1] for i in range(10)]))
    q = Quote("BTCUSDT",SOURCE,VENUE,"USDT",100,100,1,D(99),D(1),D(100),D(1))
    e = SimpleNamespace(feeds={SOURCE:"Connected"},quote=lambda *args:q,liquidity=lambda *args:True)
    p = levels(e,b,q,100)
    assert impact(p,D(1))["buy"]==0
    assert impact(p,D(2))["buy"]==pytest.approx(50)
    assert impact(p,D(11)) is None
    assert levels(e,b,q,6000) is None
    b.sequence = 2
    assert levels(e,b,q,100) is None
