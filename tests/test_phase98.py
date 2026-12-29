from dataclasses import replace
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from server import phase98, race98
from server.book import Book
from server.engine import Engine
from server.market_data.binance import SYMBOLS, SOURCE, VENUE
from server.market_data.types import Quote
from server.planner35 import MINUTE, DAY, HOUR, FEE, SLIP
from server.race98 import BTC, Race, CAPITAL, live
from server.signals98 import state
from server.models import Bar

T = 20000*DAY+3*MINUTE
ETH = "ETHUSDT"


def prices(engine,t,seq,bid="99",ask="100",size="500"):
    engine.feeds[SOURCE] = "Connected"
    for s in SYMBOLS:
        engine.sessions[s] = "OPEN"
        engine.depth[s] = {"sequence":seq}
        engine.quotes[s] = Quote(s,SOURCE,VENUE,"USDT",t,t,seq,
                                 *map(Decimal,(bid,size,ask,size)))


@pytest.fixture
def race(tmp_path):
    book = Book(tmp_path/"test.sqlite3")
    try:
        yield Race(Engine(book),T)
    finally:
        book.db.close()


def started(r):
    prices(r.engine,T,1)
    r.tick(T)
    prices(r.engine,T+300,2)
    r.tick(T+300)
    assert r.data["start"]==T+300


def test_synchronized_start_latency_size_and_idempotence(race):
    prices(race.engine,T,1)
    race.tick(T)
    prices(race.engine,T+249,2)
    race.tick(T+249)
    assert not race.data["start"]
    prices(race.engine,T+300,3,size="1")
    race.tick(T+300)
    assert not race.data["start"]
    prices(race.engine,T+500,4)
    race.tick(T+500)
    s = race.snapshot(T+500)
    assert [x["buys"] for x in s["books"].values()]==[0,0,1,3]
    assert s["books"]["C"]["positions"][BTC]["qty"]==pytest.approx(CAPITAL/100/(1+SLIP)/(1+FEE))
    assert s["books"]["D"]["cash"]==pytest.approx(0,abs=1e-8)
    r = Race(race.engine,T+600)
    r.tick(T+600)
    assert r.data["books"]["D"]["buys"]==3
    assert r.snapshot(T+6000)["books"]["D"]["net"] is None


def test_only_fresh_session_verified_depth_quotes(race):
    e = race.engine
    prices(e,T,1)
    q = e.quotes[BTC]
    for fields in (dict(source="fixture"),dict(venue="historical"),dict(currency="USD"),
                   dict(event_time=T+1),dict(event_time=T-5001),dict(sequence=2),
                   dict(ask_size=Decimal("0")),dict(bid=Decimal("NaN"))):
        e.quotes[BTC] = replace(q,**fields)
        assert BTC not in live(e,T)
    e.quotes[BTC] = q
    e.sessions[BTC] = "CLOSED"
    assert BTC not in live(e,T)
    e.feeds[SOURCE] = "Recovering"
    assert not live(e,T)


def test_swing_exit_waits_for_later_liquid_bid_and_survives_restart(race,monkeypatch):
    started(race)
    monkeypatch.setattr(race98,"swing",lambda *a:(True,{"state":"strong"},(.25,"hold"),"accepted"))
    t = T-3*MINUTE+HOUR+MINUTE
    prices(race.engine,t,3)
    race.tick(t)
    assert len(race.data["pending"])==6
    prices(race.engine,t+300,4)
    race.tick(t+300)
    assert race.data["books"]["A"]["positions"][BTC]["stop"] is None
    assert race.data["books"]["B"]["positions"][BTC]["stop"]==95
    prices(race.engine,t+700,5,bid="94")
    race.tick(t+700)
    assert race.data["pending"]["B"+BTC]["side"]=="SELL"
    r = Race(race.engine,t+800)
    prices(r.engine,t+1100,6,bid="93",size="1")
    r.tick(t+1100)
    assert r.data["books"]["B"]["sells"]==0
    prices(r.engine,t+1500,7,bid="92")
    r.tick(t+1500)
    b = r.data["books"]["B"]
    assert b["sells"]==3 and not b["positions"] and b["realized"]==pytest.approx(b["cash"]-CAPITAL)
    assert r.data["books"]["A"]["buys"]==3


def test_pause_persists_and_skipped_entries_never_replay(race,monkeypatch):
    started(race)
    monkeypatch.setattr(race98,"swing",lambda *a:(True,{"state":"up"},(.25,"stop5"),"accepted"))
    t = T-3*MINUTE+HOUR+MINUTE
    prices(race.engine,t,3)
    race.tick(t)
    race.pause(True,t+1)
    r = Race(race.engine,t+300)
    assert r.data["paused"] and not r.data["pending"]
    r.pause(False,t+400)
    prices(r.engine,t+800,4)
    r.tick(t+800)
    assert not r.data["pending"] and not r.data["books"]["A"]["positions"]


def test_relative_fill_rechecks_zone_and_trails_on_bid(race,monkeypatch):
    started(race)
    t = T+3*MINUTE
    p = dict(possible=True,stronger=True,market="range",aligned=True,blocks=[],entry=100.,
             zone=[99.,100.],stop=95.,targets=[105.,113.,120.],trail=4.,units=2.,atr=4.,
             expires=t+HOUR,style="day")
    monkeypatch.setattr(race98,"scan",lambda *a:p.copy())
    prices(race.engine,t,3)
    race.tick(t)
    assert race.data["pending"]["B"+ETH]["rule"]=="89-stronger"
    prices(race.engine,t+400,4)
    race.engine.quotes["SOLUSDT"] = replace(race.engine.quotes["SOLUSDT"],ask=Decimal(102))
    race.tick(t+400)
    assert list(race.data["books"]["B"]["positions"])==[ETH]
    prices(race.engine,t+900,5,bid="106",ask="107")
    race.tick(t+900)
    assert race.data["books"]["B"]["positions"][ETH]["stop"]==102


def test_closed_hour_state_and_api_controls(tmp_path,monkeypatch):
    hours = [Bar(i*HOUR,100,105,99,100+i*.2,10) for i in range(25)]
    assert state(hours)=="strong"
    async def offline(engine):
        engine.feeds[SOURCE]="Disconnected"
    monkeypatch.setattr(phase98,"ROOT",tmp_path)
    monkeypatch.setattr(phase98,"run_binance",offline)
    with TestClient(phase98.app,base_url="http://127.0.0.1:8799") as c:
        assert c.get("/api/race98").json()["start"] is None
        assert c.post("/api/race98/pause?paused=true").status_code==403
        assert c.post("/api/race98/pause?paused=true",headers={
            "Origin":"http://127.0.0.1:8799","X-Lab":"98"}).status_code==200
        assert c.get("/api/race98").json()["paused"]
