from decimal import Decimal as D

from server.phase20 import Observer,open_book,report,app
from server.market_data.binance import SOURCE,VENUE,OrderBook
from server.market_data.types import Quote


def test_observation_only_restart_and_disconnect(tmp_path,monkeypatch):
    assert all("POST" not in getattr(route,"methods",[]) for route in app.routes)
    path = tmp_path/"lab.sqlite3"
    with open_book(path) as book:
        e = Observer(book)
        assert not e.paper
        s = "BTCUSDT"
        e.status(SOURCE,"Connected")
        e.sessions[s] = "OPEN"
        b = OrderBook(dict(lastUpdateId=1,bids=[[99-i,100] for i in range(10)],asks=[[100+i,100] for i in range(10)]))
        for i in range(32):
            t = 1700000000000+i*1000
            b.sequence = i+1
            q = Quote(s,SOURCE,VENUE,"USDT",t,t,i+1,D(99),D(100),D(100),D(100))
            e.depth[s] = b.depth(q)
            e.on_quote(q,t)
            monkeypatch.setattr("server.probes20.now_ms",lambda:t)
            e.observe_book(b,q)
        assert e.pending
        e.status(SOURCE,"Recovering")
        assert not e.pending
    with open_book(path) as book:
        v = report(book.db,t)[0]
        assert v["market"]==v["n"]==1 and not v["crossed"]
