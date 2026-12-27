from contextlib import closing
from dataclasses import replace
import json
import sqlite3
from types import SimpleNamespace

import pandas as pd
import pytest
from server import ledger62 as lab
from server.signals62 import engulf
from server.phase62 import decode

S = "BTCUSDT"
T = 600000


def quote(t,bid=99,ask=100):
    x = dict(e="24hrTicker",E=t,L=t,s=S,b=str(bid),a=str(ask),A="10",B="10")
    return decode(json.dumps(dict(stream="btcusdt@ticker",data=x)),t)


def fill(db,t,bid=99,ask=100):
    lab.advance(db,quote(t,bid,ask),t,T,{S})


def setup(db):
    lab.init(db,T-1)
    signals = {S:{"5m":(T,[("mean",1,0,104,2),("original",-1,1,99,2)])}}
    for _ in range(2):
        lab.record(db,T-1,T,signals,T)


def test_duplicate_latency_target_and_gap():
    with closing(sqlite3.connect(":memory:")) as db:
        setup(db)
        assert db.execute("select count(*) from events").fetchone()[0]==2
        fill(db,T+249)
        assert not db.execute("select * from events where opened is not null").fetchall()
        fill(db,T+500)
        fill(db,T+1000,104,105)
        fill(db,T+1100,104,105)
        assert not db.execute("select * from events where closed is not null").fetchall()
        fill(db,T+1300,104,105)
        rows = lab.report_live(db)["live"]["5m"]
        assert rows["mean"]["BUY"]["mean"]==pytest.approx(.04-2.04*.0015)
        assert rows["original"]["SELL"]["mean"]<0
        assert rows["original"]["SELL"]["n"]==1


def test_freshness_and_interruptions():
    with closing(sqlite3.connect(":memory:")) as db:
        setup(db)
        q = quote(T+500)
        for bad in [replace(q,source="fixture"),replace(q,event_time=T-1),replace(q,ask=q.bid),
                    replace(q,event_time=T+600),replace(q,venue="other")]:
            lab.advance(db,bad,T+500,T,{S})
        lab.advance(db,q,T+500,T,set())
        lab.advance(db,q,T+6000,T,{S})
        assert db.execute("select count(*) from events where state='wait'").fetchone()[0]==2
        fill(db,T+8000)
        lab.expire(db,T+14000,set())
        lab.init(db,T+15000)
        assert db.execute("select count(*) from events where state='gap' and net is null").fetchone()[0]==2


def test_engulf_no_gap_or_late_confirmation():
    b = SimpleNamespace(atr=2.,bottom=100.,top=110.)
    x = pd.DataFrame(dict(open=[101.,99.5],high=[102.,102.],low=[99.,99.],
                          close=[99.5,101.]),index=[0,60000])
    rows = engulf(b,x,0,120000,60000,.01)
    assert rows==[("original",1,2,100.,2.)]
    assert engulf(b,x.iloc[1:],0,120000,60000,.01)==[]
    assert engulf(b,x,0,60000,60000,.01)==[]
