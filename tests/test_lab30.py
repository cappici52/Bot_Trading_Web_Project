import sqlite3
from decimal import Decimal
from dataclasses import replace
import pandas as pd
import pytest
from server.lab30 import *
from server.market_data.types import Quote
from server.market_data.binance import SOURCE,VENUE

S = 3000*WEEK+4*DAY


def tick(t):
    return Quote(SYMBOL,SOURCE,VENUE,"USDT",t,t,1,*map(Decimal,("9999","3","10000","3")))


@pytest.fixture
def db():
    c = sqlite3.connect(":memory:")
    init(c,S-DAY)
    yield c
    c.close()


def signals(db,t):
    close = pd.Series(range(1,225),index=range(S-222*DAY,S+2*DAY,DAY))
    return targets(close,S,t,accounts(db))


def test_schedule(db):
    assert pending(db,S-DAY)==S
    t = S+1000
    s = signals(db,t)
    for change in (dict(source="fixture"),dict(received_at=t-6000),dict(event_time=t+1),
                   dict(bid_size=0),dict(clock_offset_ms=2),dict(ask=Decimal("NaN"))):
        settle(db,t,replace(tick(t),**change),S,S,S,s)
    settle(db,t,tick(t),S,t-100,S,s)
    assert not db.execute("select * from journal").fetchall()
    for _ in range(2):
        settle(db,t,tick(t),S,S,S,s)
    assert db.execute("select count(*) from journal").fetchone()[0]==12
    for a in accounts(db).values():
        assert a["cash"]>=0 and a["units"]>0 and a["cost"]>a["fees"]>0
        assert a["bar"]==S-2*DAY
    t += WEEK
    expire(db,t)
    s = {k:dict(original=0.,checked=0.,bar=S+WEEK-2*DAY) for k in s}
    settle(db,t,tick(t),t-800,t-500,S+WEEK,s)
    assert all(v["units"]<1e-10 and 0<v["cash"]<CAPITAL for v in accounts(db).values())


def test_late(db):
    t = S+5*3600000
    expire(db,t)
    s = signals(db,t)
    s["flex.vote"]["checked"] = 0.
    settle(db,t,tick(t),t-1000,t-500,S,s)
    assert accounts(db)["strict.hold"]["units"]==0
    assert accounts(db)["flex.hold"]["units"]>0
    assert accounts(db)["flex.vote"]["reason"]=="changed"
    expire(db,S+3*WEEK+DAY)
    assert db.execute("select count(*) from journal").fetchone()[0]==48


def test_pause_and_depth(db):
    t = S+500
    s = signals(db,t)
    db.execute("update config set paused=1")
    db.commit()
    settle(db,t,tick(t),S,S,S,s)
    assert not db.execute("select * from journal").fetchall()
    db.execute("update config set paused=0")
    db.commit()
    settle(db,t,replace(tick(t),ask_size=Decimal(".01")),S,S,S,s)
    assert accounts(db)["flex.hold"]["reason"]=="depth"
