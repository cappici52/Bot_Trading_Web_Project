import asyncio
import json
from contextlib import ExitStack
from dataclasses import replace
from decimal import Decimal as D

import httpx
import pytest

from server import allocation_forward as study
from server.engine import Engine
from server.main import create_app
from server.market_data.binance import SOURCE, SYMBOLS, VENUE
from server.market_data.types import Quote
from server.models import Bar
from server.strategy_forward import open_book

DAY = study.DAY
AT = 20000*DAY+study.HOUR


def setup(root, stack):
    engine = Engine(stack.enter_context(open_book(root/"test.db")),production=True)
    engine.status(SOURCE,"Connected")
    for s in SYMBOLS:
        engine.sessions[s] = "OPEN"
        engine.instrument_rules[s] = {
            "LOT_SIZE":{"minQty":".01","maxQty":"10000","stepSize":".01"},
            "PRICE_FILTER":{"tickSize":".01"},"MIN_NOTIONAL":{"minNotional":"5"}}
    return study.AllocationForward(engine,stack)


def tick(worker, at, **change):
    for s in SYMBOLS:
        q = Quote(s,SOURCE,VENUE,"USDT",at,at,at,D("100"),D("1000"),D("100.01"),D("1000"))
        worker.source.quotes[s] = replace(q,**change)
    worker.step(at)


def evidence(book, day, passive):
    return dict(regime="up",active=.5,passive=.3,fast=2.,slow=1.,close=3.)


def test_only_current_eligible_quotes_can_start_or_fill(tmp_path,monkeypatch):
    monkeypatch.setattr(study,"signal",evidence)
    with ExitStack() as stack:
        worker = setup(tmp_path,stack)
        for change in (dict(source="fixture"),dict(event_time=AT-6000),dict(venue="test"),
                       dict(bid_size=D(0)),dict(ask=D(99))):
            tick(worker,AT,**change)
            assert worker.ready is None
        tick(worker,AT)
        tick(worker,AT+1)
        tick(worker,AT+100)
        assert all(len(a.paper.open_orders())==3 and not a.paper.positions() for a in worker.arms.values())
        tick(worker,AT+300,source="fixture")
        assert all(not a.paper.open_orders() and not a.paper.positions() for a in worker.arms.values())
        assert worker.report(AT+301)["rows"]["active"]["net"] is None


def test_persist_decisions_and_daily_reduction(tmp_path,monkeypatch):
    monkeypatch.setattr(study,"signal",evidence)
    with ExitStack() as stack:
        w = setup(tmp_path,stack)
        for offset in (0,1,400,500):
            tick(w,AT+offset)
        report = w.report(AT+500)
        json.dumps(report,allow_nan=False)
        assert report["observed"]==1 and report["rows"]["active"]["fills"]==3
        assert 4990 < report["rows"]["active"]["cash"] < 5010
        assert 6990 < report["rows"]["passive"]["cash"] < 7010
        assert all(d["status"]=="FILLED" for d in report["decisions"][0]["actions"])
        assert not w.source.paper.positions()
        assert w.report(AT+6000)["rows"]["active"]["net"] is None
    with ExitStack() as stack:
        w = setup(tmp_path,stack)
        tick(w,AT+600)
        assert w.count==1 and not w.arms["active"].paper.open_orders()
        monkeypatch.setattr(study,"signal",lambda *args: evidence(*args)|dict(active=0.,regime="down"))
        for offset in (0,1,400):
            tick(w,AT+DAY+offset)
        assert not w.arms["active"].paper.positions()
        assert len(w.arms["passive"].paper.positions())==3
        assert w.count==2 and w.report(AT+DAY+400)["gaps"]>0
        w.db.execute("UPDATE protocol SET config='{}'")
        w.db.commit()
    with ExitStack() as stack:
        w = setup(tmp_path,stack)
        tick(w,AT+2*DAY)
        assert w.state=="locked" and w.count==2


def test_halt_and_ninety_day_checkpoint(tmp_path,monkeypatch):
    monkeypatch.setattr(study,"signal",evidence)
    with ExitStack() as stack:
        w = setup(tmp_path,stack)
        tick(w,AT)
        tick(w,AT+1)
        w.source.halt(True)
        tick(w,AT+500)
        assert w.state=="halted" and all(not a.paper.open_orders() for a in w.arms.values())
        w.source.halt(False)
        for i in range(2,91):
            tick(w,AT+i*DAY)
            tick(w,AT+i*DAY+1)
        assert w.completed is None and w.count==90
        tick(w,AT+90*DAY+500)
        assert w.state=="complete"
        saved = w.report(AT+91*DAY)
        assert len(saved["periods"]["daily"])==90
        assert 12<=len(saved["periods"]["weekly"])<=14
        assert 3<=len(saved["periods"]["monthly"])<=4


def test_history_is_signal_only_and_excludes_open_day(tmp_path):
    with ExitStack() as stack:
        w = setup(tmp_path,stack)
        tick(w,AT)
        assert w.state=="history" and w.started is None
        day = AT-study.HOUR
        for interval,count,step in (("1d",120,DAY),("4h",270,4*study.HOUR)):
            for s in SYMBOLS:
                bars = [Bar(day-i*step,500-i,501-i,499-i,500-i,1) for i in range(count,0,-1)]
                w.source.book.save_market_bars(SOURCE,VENUE,"USDT",s,interval,bars,AT)
        result = study.signal(w.source.book,day,None)
        assert result["regime"]=="up" and 0<=result["passive"]<=.5
        w.source.book.save_market_bars(SOURCE,VENUE,"USDT","BTCUSDT","1d",[Bar(day,1,1,1,1,1)],AT)
        assert study.signal(w.source.book,day,None)==result


def test_periods_use_previous_close_and_initial_cash():
    marks = [dict(at=AT,active=110.,passive=100.),dict(at=AT+1,active=120.,passive=100.),
             dict(at=AT+DAY,active=108.,passive=105.)]
    rows = study.periods(marks,100.)["daily"]
    assert [r["active"] for r in rows]==pytest.approx([-10.,20.])


def test_offline_report_unavailable(tmp_path):
    async def check():
        app = create_app(tmp_path/"test.db",live=False)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://localhost") as c:
            assert (await c.get("/api/allocation-forward")).status_code==503
            assert (await c.post("/api/allocation-forward")).status_code==405
    asyncio.run(check())
