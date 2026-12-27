from dataclasses import replace
from decimal import Decimal
import sqlite3

from server.ledger60 import (BTC, HELD, WEEK, DAY, WINDOW, CAPITAL, upcoming, init, save,
                             execute, snapshot, current, cash)
from server.market_data.types import Quote

T = 5*DAY
S = HELD[0]


def tick(s=S, t=T+500):
    return Quote(s,"Binance","Binance Spot","USDT",t,t,1,
                 *map(Decimal, ("99","1000","100","1000")))


def setup(db):
    init(db,T-DAY)
    save(db,T,T-DAY,dict(targets=dict(A=HELD,B=[],C=[],D=HELD,E=[BTC])))


def test_reject_ineligible_expired_and_early():
    db = sqlite3.connect(":memory:")
    setup(db)
    q = tick()
    ahead = replace(q,event_time=T+550)
    assert not current(ahead,T+500,T,{S})
    assert current(ahead,T+551,T,{S})
    assert not current(replace(q,event_time=T+1600),T+1601,T,{S})
    for bad in [replace(q,source="fixture"),replace(q,bid=q.ask),replace(q,venue="other"),
                replace(q,event_time=T-1),replace(q,event_time=T+501),replace(q,ask_size=Decimal(".01")),
                replace(q,bid=Decimal("NaN")),tick(t=T+100)]:
        execute(db,bad,T+500,T,{S})
    for now,session,active in [(T+500,T,set()),(T+6000,T,{S}),(T+500,T-30000,{S})]:
        execute(db,q,now,session,active)
    execute(db,tick(t=T+WINDOW),T+WINDOW,T+WINDOW,{S})
    assert cash(db,"A")==CAPITAL
    assert upcoming(T-1)==T and upcoming(T+WINDOW)==T+WEEK


def test_weekly_risk_cap_restart_and_late_sell(tmp_path):
    path = tmp_path/"paper.sqlite"
    db = sqlite3.connect(path)
    setup(db)
    for s in (*HELD,BTC):
        execute(db,tick(s),T+500,T,{s})
    db.close()
    db = sqlite3.connect(path)
    assert init(db,T+999)==T-DAY
    execute(db,tick(),T+999,T,{S})
    assert abs(cash(db,"D")-7500)<1e-8 and abs(cash(db,"A"))<1e-8
    assert cash(db,"B")==CAPITAL and cash(db,"E")==0
    late = T+WEEK+WINDOW
    assert snapshot(db,{S:tick()},late,T,{S})["books"]["A"]["value"] is None
    for s in (*HELD,BTC):
        execute(db,tick(s,late),late,late,{s})
    assert abs(cash(db,"A")-CAPITAL*.99*.9985/1.0015)<1e-8
    assert cash(db,"E")==0
    assert db.execute("select count(*) from trades where exited is null").fetchone()[0]==1
    db.close()
