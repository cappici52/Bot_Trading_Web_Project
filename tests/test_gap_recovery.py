import json
import sqlite3

import httpx
import pytest

from server import gap_recovery as g

M = g.MINUTE
SLOT = 20000*g.DAY+g.HOUR


def study(tmp_path):
    path = tmp_path/"sample.sqlite3"
    root = tmp_path/"sample.sqlite3.phase15"
    root.mkdir()
    with sqlite3.connect(root/"study.sqlite3") as db:
        db.executescript("""
        CREATE TABLE protocol(config,started,completed);
        CREATE TABLE marks(minute);
        CREATE TABLE decisions(day,at,evidence);
        """)
        db.execute("INSERT INTO protocol VALUES(?,?,NULL)",(json.dumps(g.PROTOCOL),SLOT-2*M))
        db.executemany("INSERT INTO marks VALUES(?)",[(SLOT//M-2,),(SLOT//M+2,)])
        db.executemany("INSERT INTO decisions VALUES(?,?,?)",[
            (SLOT-g.HOUR-g.DAY,SLOT-2*M,'{"active":0}'),
            (SLOT-g.HOUR,SLOT+2*M,'{"active":0.5}')])
    return path


def test_gap_late_signal_cache_and_no_forward_writes(tmp_path,monkeypatch):
    path = study(tmp_path)
    now = SLOT+5*M
    before = g.snapshot(path,now)
    assert before[0]["pending"]==2 and before[0]["missing"]==5
    calls = []
    def transport(request):
        calls.append(request.url)
        if request.url.path.endswith("/time"):
            return httpx.Response(200,json={"serverTime":now})
        p = request.url.params
        step = M if p["interval"]=="1m" else g.DAY
        if step==g.DAY:
            assert int(p["endTime"])==SLOT-g.HOUR-1
        return httpx.Response(200,json=[[t,i,i+2,i,i+1,1,t+step-1] for i,t in enumerate(
            range(int(p["startTime"]),int(p["endTime"]),step),1)])
    monkeypatch.setattr(g.time,"sleep",lambda _:None)
    with sqlite3.connect(":memory:") as db, httpx.Client(transport=httpx.MockTransport(transport)) as client:
        for _ in range(2):
            report = g.analyze(*g.snapshot(path,now),g.Archive(db,client,now))
            assert report["recovered"]==3
            assert report["gaps"][0]["moves"]["BTCUSDT"]==[0,400,300]
            assert report["signals"]==[dict(at=SLOT,previous=0,target=.5,actual=SLOT+2*M)]
        assert len(calls)==5
    assert g.snapshot(path,now)==before


@pytest.mark.parametrize("mode",["rate","missing","unclosed","wrong","invalid"])
def test_bad_history_unavailable_and_cooldown_persists(monkeypatch,mode):
    monkeypatch.setattr(g.time,"sleep",lambda _:None)
    monkeypatch.setattr(g,"now_ms",lambda:SLOT+M)
    def transport(request):
        if request.url.path.endswith("/time"):
            return httpx.Response(200,json={"serverTime":SLOT if mode=="unclosed" else SLOT+M})
        if mode=="rate":
            return httpx.Response(429,headers={"Retry-After":"900"})
        row = [SLOT,1,2,1,3 if mode=="invalid" else 1,1,SLOT+M-(2 if mode=="wrong" else 1)]
        return httpx.Response(200,json=[] if mode=="missing" else [row])
    with sqlite3.connect(":memory:") as db, httpx.Client(transport=httpx.MockTransport(transport)) as client:
        assert not g.Archive(db,client,SLOT+M).read("BTCUSDT",M,SLOT,SLOT+M)
        assert g.Archive(db,client,SLOT+(14 if mode=="rate" else 2)*M).remaining==0


def test_skipped_decision_is_not_a_fill(tmp_path):
    report,gaps,decisions = g.snapshot(study(tmp_path),SLOT+4*M)
    decisions.pop(SLOT-g.HOUR)
    class Unavailable:
        def read(self,*args):
            return []
    result = g.analyze(report,gaps,decisions,Unavailable())
    assert result["recovered"]==0
    assert result["signals"]==[dict(at=SLOT,previous=0,target=None,actual=None)]
