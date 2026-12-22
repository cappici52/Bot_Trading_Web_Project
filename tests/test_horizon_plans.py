from contextlib import ExitStack
from decimal import Decimal as D

from server.horizon_plans import Arena
from server.horizons import STYLES, SYMBOLS, DAY, MINUTE
from server.market_data.binance import SOURCE, VENUE
from server.market_data.types import Quote


def test_simulation_sequence_and_stop(tmp_path):
    start = 20000*DAY
    with ExitStack() as stack:
        arena = Arena(tmp_path,stack)
        row = dict(ema=.01,trend=.02,rsi=65,momentum=.01,volume=2,support=90,resistance=110,atr=.01)
        arena.scan = {r:dict(end=start,rows={s:row for s in SYMBOLS}) for r in STYLES}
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
        plan = arena.plans["A",SYMBOLS[0]]
        assert plan["action"]=="BUY" and plan["stop"]<plan["entry"]<plan["targets"][0]
        step(100)
        assert arena.plans["A",SYMBOLS[0]]["quantity"]==plan["quantity"]
        assert all(not a.paper.positions() for a in arena.arms.values())
        step(500)
        assert all(len(a.paper.positions())==3 for a in arena.arms.values())
        step(800,99)
        step(1200,99)
        assert not arena.arms["A"].paper.positions()
        assert len(arena.arms["F"].paper.positions())==3
        step(73*60*MINUTE)
        assert arena.plans["D",SYMBOLS[0]]["reason"]=="timeout"
        step(73*60*MINUTE+500)
        assert not arena.arms["D"].paper.positions()
        arena.halt(True)
        step(74*60*MINUTE)
        assert not arena.plans
