from contextlib import ExitStack
from dataclasses import replace
from decimal import Decimal as D

from server.engine import Engine
from server.league import League, eligible
from server.market_data.binance import SOURCE, SYMBOLS, VENUE
from server.market_data.types import Quote
from server.models import Bar
from server.strategy_forward import HOUR, open_book

AT = HOUR*500000


def setup(path, stack):
    engine = Engine(stack.enter_context(open_book(path)), production=True)
    engine.status(SOURCE, "Connected")
    for s in SYMBOLS:
        engine.sessions[s] = "OPEN"
        engine.instrument_rules[s] = {
            "LOT_SIZE":{"minQty":".01","maxQty":"10000","stepSize":".01"},
            "PRICE_FILTER":{"tickSize":".01"}, "MIN_NOTIONAL":{"minNotional":"5"},
        }
    return League(engine,stack,AT-1000)


def tick(league, offset, bid="99.99", delta=-1):
    at = AT+offset
    for s in SYMBOLS:
        league.source.quotes[s] = Quote(s,SOURCE,VENUE,"USDT",at,at,offset+1,
                                         D(bid),D(1000),D(bid)+D(".01"),D(1000))
        league.source.depth[s] = {"sequence":offset+1,"imbalance":5}
        league.source.minute_flow[s] = {"minute":AT-60000,"delta":delta}
    league.step(at)


def test_shared_start_filtered_entries_and_audited_fills(tmp_path,monkeypatch):
    path = tmp_path/"main.db"
    symbol = SYMBOLS[0]
    with ExitStack() as stack:
        league = setup(path,stack)
        engine = league.source
        engine.book.save_market_bars(SOURCE,VENUE,"USDT",symbol,"1h",
            [Bar(AT-i*HOUR,100,101,99,100,1) for i in range(250,0,-1)],AT)
        monkeypatch.setattr("server.league.decide",lambda row,strategy: ("BUY","Trending",[]))
        tick(league,0)
        assert len(league.arms["H"].paper.open_orders())==3
        assert not league.arms["A"].paper.open_orders()
        engine.league_hours[symbol]=AT-HOUR
        tick(league,100)
        tick(league,200)
        assert all(len(league.arms[k].paper.open_orders())==1 for k in "ABCDE")
        assert not any(league.arms[k].paper.open_orders() for k in "FG")
        tick(league,500)
        assert not engine.paper.positions() and not engine.paper.open_orders()
        assert len(league.arms["H"].paper.positions())==3
        assert [r[0] for r in league.arms["A"].book.db.execute("SELECT sequence FROM study_quotes ORDER BY id")]==[101,501]
        tick(league,900,"105")
        tick(league,1300,"105")
        result=league.report(AT+1300)
        assert len(result["rows"])==8 and len(result["decisions"])==1
        rows={r["role"]:r for r in result["rows"]}
        assert rows["H"]["closed"]==0 and len(rows["H"]["held"])==3
        assert rows["A"]["wins"]==1 and rows["A"]["regimes"]["Trending"]["net"]>0
        assert rows["A"]["rank"]==rows["E"]["rank"] and rows["A"]["fees"]>0
        assert not rows["G"]["enabled"] and "rank" not in rows["F"]
        assert not any("rank" in r for r in league.report(AT+6500)["rows"])
    with ExitStack() as stack:
        league=setup(path,stack)
        tick(league,2000)
        assert len(league.arms["H"].paper.positions())==3
        assert not league.arms["H"].paper.open_orders()
        assert len(league.report(AT+2000)["decisions"])==1


def test_unsupported_quotes_and_emergency_stop(tmp_path):
    with ExitStack() as stack:
        league=setup(tmp_path/"main.db",stack)
        tick(league,0)
        q=league.source.quotes[SYMBOLS[0]]
        for change in (dict(source="fixture"),dict(event_time=AT-5001),dict(ask_size=D(0)),dict(ask=q.bid)):
            assert not eligible(replace(q,**change),q.symbol,AT)
        league.source.halt(True)
        tick(league,300)
        assert not league.arms["H"].paper.open_orders()
        assert not league.arms["H"].paper.positions()
        assert league.report(AT+300)["halted"]
