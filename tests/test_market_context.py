import asyncio
from collections import deque
from datetime import datetime

import httpx
import pytest

from server.book import Book
from server.engine import Engine
from server.market_context import MarketContext, compare_flow, event_risk, parse_sample
from server.market_data.binance import flow_surprise
from server.observations import Observations


def test_closed_flow_requires_contiguous_prior_minutes():
    history = deque(maxlen=30)
    for i in range(30):
        assert flow_surprise(history, {"minute":60000*i, "delta":i})["z"] is None
    alert = flow_surprise(history, {"minute":60000*30, "delta":-100})
    assert alert["prior"] == 30 and alert["z"] > 3
    assert flow_surprise(history, {"minute":60000*32, "delta":100})["prior"] == 0
    assert flow_surprise(history, None) is None and not history


def test_derivatives_timestamps_and_access(monkeypatch):
    at = 1_800_000_000_000
    monkeypatch.setattr("server.market_context.now_ms",lambda:at)
    key = "BTCUSDT"
    data = {"symbol":key,"time":at,"openInterest":"300","lastFundingRate":"-0.0001"}
    for change in ({"time":at-15001},{"time":at+1001},{"symbol":"OTHER"},{"openInterest":"NaN"},{"openInterest":"-1"}):
        with pytest.raises(ValueError):
            parse_sample(data|change,key,"openInterest",at)
    context = MarketContext(None,None)
    calls = []

    async def fetch(status):
        def handler(request):
            assert request.method=="GET" and request.url.path in ("/fapi/v1/premiumIndex","/fapi/v1/openInterest")
            calls.append(request)
            return httpx.Response(status,json=data|{"symbol":request.url.params["symbol"]},
                                  headers={"Retry-After":"123"})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            await context.poll(client)

    asyncio.run(fetch(200))
    assert len(calls)==6
    assert context.snapshot(key,at)["funding"]["value"] == -.0001
    assert context.snapshot(key,at+90001)["interest"] is None
    asyncio.run(fetch(429))
    assert context.blocked_until == at+123000 and not context.samples
    asyncio.run(fetch(200))
    assert len(calls)==7
    context.blocked_until = 0
    asyncio.run(fetch(451))
    assert context.blocked_until == float("inf") and not context.samples


def test_fed_eastern_window_and_late_release():
    at = int(datetime.fromisoformat("2026-01-27T01:00:00+00:00").timestamp()*1000)
    meeting = {"checked":at,"data":[["2026-01-28","2026-01-29"]]}
    old = [{"published":at-7_200_001}]
    assert event_risk(meeting,old,at)["risk"]=="Outside Fed window"
    assert event_risk(meeting,old,at+4*3600000)["risk"]=="Meeting today or tomorrow"
    assert event_risk(None,[{"published":at}],at)["risk"]=="Recent Fed release"
    assert event_risk(None,[],at)["risk"]=="Unavailable"


def test_flow_comparison_uses_matched_population(tmp_path):
    path=tmp_path/"comparison.db"
    book=Book(path)
    Observations(Engine(book,production=True))
    with book.db:
        for i,(side,delta,imbalance) in enumerate([("BUY",1,1),("SELL",-1,-2),("BUY",-1,1),
                                                   ("BUY",None,1),("SELL",0,-2)]):
            book.db.execute("INSERT INTO setup_observations(id,symbol,frame,side,status,pnl,exit_reason,opened) "
                            "VALUES (?,'BTCUSDT','1h',?,'CLOSED',1,'TP2',1800000000000)",(i,side))
            book.db.execute("INSERT INTO setup_forecasts(id,score) VALUES (?,50)",(i,))
            book.db.execute("INSERT INTO setup_liquidity(id,delta,imbalance) VALUES (?,?,?)",(i,delta,imbalance))
    result = compare_flow(path,"All","All","All")
    assert result["baseline"]["closed"]==4 and result["aligned"]["closed"]==2
    assert compare_flow(path,"BTCUSDT","1h","SELL")["aligned"]["closed"]==1
    assert compare_flow(path,"ETHUSDT","1h","SELL")["baseline"]["rate"] is None
    book.db.close()
