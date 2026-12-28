import copy
import sqlite3

import pytest

from server.phase91 import preserve, recover
from server.gap_recovery import Archive
from server.recovery91 import MINUTE as M, SLIP, FEE, review, stats, replay

P = dict(created=5,entry=100,expires=5*M,stop=95,targets=[105,110,115],units=2,
         zone=[99,100],blocks=[],style="swing",trail=5)
X = dict(entry=100.05,entryQuote=dict(at=M+5),stop=95,reached=0,until=10*M,cause="restart")
BAR = (100,102,99,101)


def test_confirmed_uses_saved_fill_and_ignores_entry_minute():
    x = copy.deepcopy(X)
    bars = {M:(100,120,90,95),2*M:(100,109,96,106),3*M:(102,106,99,103)}
    assert replay(P,x,bars,4*M-1)["outcome"]=="pending"
    r = replay(P,x,bars,4*M)
    assert r["entered"]==M+5 and r["reached"]==1 and r["stopAtExit"]==104
    assert r["sell"]==pytest.approx(102*(1-SLIP))
    assert r["pnl"]==pytest.approx(2*(r["sell"]*(1-FEE)-100.05*(1+FEE)))
    assert x==X and replay(P,x,bars,4*M)==r


def test_last_proof_and_trigger_preserve_existing_stop():
    x = dict(X,last=dict(at=3*M+1),stop=104,reached=1)
    assert replay(P,x,{4*M:BAR},5*M)["stopAtExit"]==104
    x.update(trigger=dict(at=5*M-100),reason="tp3",reached=3)
    r = replay(P,x,{6*M:BAR},7*M)
    assert r["reason"]=="tp3" and r["exitMinute"]==6*M
    assert replay(P,{"entry":99},{},9*M)["outcome"]=="unavailable"


def test_missing_and_invalid_bars_never_skip_to_future_target():
    for bars in ({},{2*M:(100,102,105,106)}):
        r = replay(P,X,{**bars,3*M:(100,120,96,115)},4*M)
        assert r["outcome"]=="gap" and "pnl" not in r
    r = replay(P,X,{2*M:(100,120,94,100)},3*M)
    assert r["ambiguous"] and r["reason"]=="stop" and r["reached"]==0


def test_forward_recovered_wait_and_hold_are_separate():
    rows = [dict(id=i,plan=P,state=state,symbol="ETHUSDT",progress=x) for i,(state,x) in
            enumerate([("CLOSED",dict(X,pnl=-1)),("INTERRUPTED",X),
                       ("INTERRUPTED",dict(cause="gap")),("HOLD",{}),("TRACKING",X)])]
    before = copy.deepcopy(rows)
    items = review(3*M,rows,{"ETHUSDT":{M:BAR,2*M:(100,116,99,115)}})
    assert [r["group"] for r in items]==["forward","recovered","unconfirmed","held","forward"]
    assert stats([items[0],items[4]])["net"]==-1
    assert stats([items[4]])["net"] is None
    assert items[1]["reached"]==3 and rows==before


def test_cache_restart_and_bounded_closed_only_requests(tmp_path):
    path = tmp_path/"minutes.sqlite"
    with sqlite3.connect(path) as db:
        Archive(db,None,4*M)
        preserve(db,{"ETHUSDT":{M:BAR,3*M:BAR}},3*M)
    db.close()
    with sqlite3.connect(path) as db:
        bars = {"ETHUSDT":{}}
        preserve(db,bars,4*M)
        assert bars["ETHUSDT"]=={M:BAR}
        archive = Archive(db,None,4*M)
        def read(s,step,start,end):
            assert (s,step,start,end)==("ETHUSDT",M,2*M,4*M)
            return [(2*M,*BAR),(3*M,*BAR)]
        archive.read = read
        gap = dict(outcome="gap",group="recovered",symbol="ETHUSDT",missing=2*M)
        recover(archive,bars,[gap,gap],4*M+1000)
        assert len(bars["ETHUSDT"])==3
    db.close()
