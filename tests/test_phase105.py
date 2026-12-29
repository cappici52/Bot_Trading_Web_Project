from types import SimpleNamespace
import sqlite3

import pytest

from server import live105
from server.phase105 import analyze
from server.plans100 import M, DAY


def row(net,market="range"):
    return dict(start=DAY,net=net,market=market,gross=net+.003,stress=net-.0015,double=net-.003,reason="time")


def test_pairs_include_skipped_and_exclude_down():
    report=analyze([(row(.01),row(.03)),(row(.01,"down"),row(-.02,"down")),(row(-.01),None)])
    assert report["btc"]["n"]==1 and report["retest"]["n"]==2
    assert report["btc"]["perOpportunity"]==pytest.approx(.01)
    assert report["btc"]["delta"]["mean"]==pytest.approx(.02/3)
    assert not report["btc"]["positive"] and report["btc"]["ci"] is None
    assert analyze([(row(.02),None)])["retest"]["net"] is None


def test_clocks_and_separate_keys(monkeypatch):
    original=SimpleNamespace(symbols=("X",),engine=SimpleNamespace(book=None),
                             eligible=None,tick_size=lambda s:.01)
    db=sqlite3.connect(":memory:")
    trial=live105.Trial(original,db)
    def create(book,s,f,cut,tick):
        assert cut==DAY
        yield dict(key="X/1d/BREAKOUT")
    monkeypatch.setattr(live105,"create",create)
    assert not list(trial.schedule(DAY+M))
    keys=set()
    for now in (DAY,DAY+live105.NOON+30*M):
        (frame,cut),=trial.schedule(now)
        plans=trial.generate("X",frame,cut,now)
        assert all(p["activation"]==now and p["cut"]==cut for p in plans)
        keys.update(p["key"] for p in plans)
    assert len(keys)==4
    db.close()


def test_retest_requires_later_closed_bar_and_delayed_quotes(monkeypatch):
    p=dict(stage="waiting",kind="retest",level=100,risk=5,stop=95,side=1,expires=DAY,
           symbol="X",market="range",checked=5*M,breakAt=5*M,frame="1d",hit=0)
    def quote(t,bid=100):
        return SimpleNamespace(bid=bid,ask=bid+.01,received_at=t,sequence=t,ask_size=5,bid_size=5)
    bar=SimpleNamespace(open=99,low=98,close=101)
    monkeypatch.setattr(live105,"candles",lambda *a:[bar])
    t=10*M
    for at,stage in [(t-1,"waiting"),(t,"ready"),(t+249,"ready"),(t+250,"open")]:
        live105.step(p,None,quote(at),at)
        assert p["stage"]==stage
    live105.step(p,None,quote(t+500,106),t+500)
    assert p["stop"]==95 and p["stage"]=="open"
    live105.step(p,None,quote(t+750,110),t+750)
    assert p["stage"]=="closing"
    live105.step(p,None,quote(t+1000,110),t+1000)
    assert p["result"]["reason"]=="target" and p["result"]["double"]<p["result"]["net"]

def test_report_keeps_sessions_separate_and_btc_is_subset(tmp_path,monkeypatch):
    import json
    monkeypatch.setattr(live105,"ROOT",tmp_path)
    db=sqlite3.connect(tmp_path/"forward.sqlite3")
    db.execute("CREATE TABLE samples(stage,data)")
    for stage,session,market in [("closed","07","down"),("closed","12","strong"),("gap","12","up")]:
        plan=dict(kind="retest",cut=DAY,level=100,risk=5,symbol="X",session=session,market=market,result=row(.01,market))
        db.execute("INSERT INTO samples VALUES(?,?)",(stage,json.dumps(plan)))
    db.commit()
    db.close()
    x=live105.report()["forward"]
    assert "ALL/07/btc" not in x and x["X/07/retest"]["score"]["n"]==1
    assert x["ALL/12/btc"]["counts"]=={"closed":1,"gap":1}
    assert x["ALL/12/btc"]["score"]["n"]==1
