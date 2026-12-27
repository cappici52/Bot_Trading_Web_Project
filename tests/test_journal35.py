import sqlite3
from decimal import Decimal
from dataclasses import replace
from server.journal35 import *
from server.planner35 import levels
from server.market_data.types import Quote
from server.market_data.binance import SOURCE,VENUE


def tick(t,bid):
    b = Decimal(str(bid))
    return Quote(SYMBOLS[0],SOURCE,VENUE,"USDT",t,t,t,b,Decimal(100),b+Decimal(".01"),Decimal(100))


def test_compact_page_preserves_frozen_context_and_offsets():
    db = sqlite3.connect(":memory:")
    init(db)
    for i in range(3):
        row = create(db,SYMBOLS[0],dict(bar=i, created=i, action="HOLD", state="range", scale="1h"))
    transition(db,row,"CLOSED",5,pnl=-3)
    page = compact_page(db,0)
    assert page["stats"] == [dict(total=3)]
    assert page["journal"][0] == dict(id=3,symbol=SYMBOLS[0],state="CLOSED",
                                      plan=dict(scale="1h",state="range"),progress=dict(pnl=-3))
    assert compact_page(db,1)["journal"] == page["journal"][1:]


def test_forward():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    init(db)
    p = dict(**levels(100,2),action="WAIT_CONFIRM",bar=0,created=1000,expires=60000,score=80,style="day")
    row = create(db,SYMBOLS[0],p)
    assert not create(db,SYMBOLS[0],dict(p,bar=1))
    q = tick(1300,99.9)
    for x in [tick(1100,99.9),replace(q,source="history"),replace(q,ask_size=Decimal(".01")),
              replace(q,event_time=1400),replace(q,received_at=-5000)]:
        advance(db,row,x,1300,"yes")
    assert row["state"]=="WAIT_CONFIRM"
    advance(db,row,q,1300,"yes")
    assert active(db)[0]["state"]=="TRACKING"
    advance(db,row,tick(1500,106),1500,"yes")
    assert row["progress"]["reached"]==2 and row["progress"]["stop"]==103
    advance(db,row,tick(1700,102),1700,"yes")
    advance(db,row,tick(1800,102),1800,"yes")
    assert row["state"]=="EXIT_PENDING"
    advance(db,row,tick(2100,102),2100,"yes")
    assert stats(db)[0]["wins"]==1 and not active(db)
    assert not create(db,SYMBOLS[0],p)
    assert db.execute("SELECT count(*) FROM events35").fetchone()[0]==5
    other = create(db,SYMBOLS[1],p)
    advance(db,other,replace(tick(61000,99),symbol=SYMBOLS[1]),61000,"yes")
    assert other["state"]=="EXPIRED"
    db.close()
