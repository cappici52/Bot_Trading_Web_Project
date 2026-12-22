from contextlib import ExitStack
from decimal import Decimal as D

from fastapi.testclient import TestClient
from server.edge_forward import Pilots
from server.phase18 import create_app
from server.horizons import STYLES, SYMBOLS, DAY, MINUTE
from server.market_data.binance import SOURCE, VENUE
from server.market_data.types import Quote



def test_no_accounts_and_controls(tmp_path):
    with TestClient(create_app(tmp_path,False),base_url="http://localhost") as client:
        assert client.get("/api/edge").json()["pilots"]==[]
        assert client.post("/api/edge/halt").status_code==403
        for action in ("halt","resume"):
            result = client.post("/api/edge/"+action,headers={"origin":"http://localhost","x-paper-desk":"phase18"})
            assert result.json()["halted"]==(action=="halt")


def test_exit_after_fresh_fill(tmp_path):
    start = 20000*DAY
    with ExitStack() as stack:
        arena = Pilots(tmp_path,stack,{"A-trend":dict(role="A",rule="trend",policy="fixed")})
        arena.since = start-1
        arena.signals = {"A-trend":(start,{s:dict(atr=.01,state="up",trend=True) for s in SYMBOLS})}
        source = arena.source
        source.status(SOURCE,"Connected")
        for s in SYMBOLS:
            source.sessions[s] = "OPEN"
            source.instrument_rules[s] = {"LOT_SIZE":{"minQty":".01","maxQty":"10000","stepSize":".01"},
                                          "PRICE_FILTER":{"tickSize":".01"}}

        def step(t,price=100,lag=0):
            for s in SYMBOLS:
                source.quotes[s] = Quote(s,SOURCE,VENUE,"USDT",start+t-lag,start+t,t+1,
                                         D(price),D(1000),D(price)+D(".01"),D(1000))
            arena.step(start+t)

        step(0,lag=6000)
        assert not arena.started
        step(1)

        p = arena.arms["A-trend"].paper
        assert p.open_orders() and not p.positions()
        step(500)
        assert p.positions()
        step(1000,98)
        assert p.open_orders()[0]["side"]=="SELL"
        step(1600,98)
        assert not p.positions()
        step(2000)
        assert not p.open_orders()
