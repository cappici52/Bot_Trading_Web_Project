import asyncio
import json
import sqlite3

import httpx
import pytest

from server.loss_audit import HOUR, breakdown, live_report, replay
from server.main import create_app
from server.models import Bar
from server.decisions import swing_frame


def test_partial_fills_group_by_entry_in_bangkok_and_ignore_open_positions(tmp_path):
    path = tmp_path/"fills.db"
    with sqlite3.connect(path) as db:
        db.executescript("""
        CREATE TABLE paper_fills(id INTEGER PRIMARY KEY,symbol,side,time,quantity,pnl,fee,reason,order_id);
        CREATE TABLE study_quotes(fill_id,order_id,bid,ask);
        INSERT INTO paper_fills VALUES
            (1,'BTCUSDT','BUY',61200000,100000000,NULL,10000000,'Trending',1),
            (2,'BTCUSDT','BUY',61201000,100000000,NULL,10000000,'Trending',1),
            (3,'BTCUSDT','SELL',68400000,100000000,-20000000,10000000,'Stop loss',2),
            (4,'BTCUSDT','SELL',68401000,100000000,-20000000,10000000,'Stop loss',2),
            (5,'SOLUSDT','BUY',69000000,100000000,NULL,10000000,'Ranging',3);
        INSERT INTO study_quotes VALUES
            (1,1,'99','101'),(2,1,'99','101'),(3,2,'101','103'),(4,2,'101','103'),(5,3,'4','6');
        """)
    db.close()
    result = live_report(path)
    total = result["total"]
    assert result["open"]==1 and total["count"]==1 and total["flipped"]==1
    assert total["fees"]==.4 and total["gross"]==4 and total["net"]==-.4
    assert total["friction"]==4 and result["groups"]["session"][0]["name"]=="00:00–05:59"
    assert result["groups"]["regime"][0]["name"]=="Trending"
    assert result["groups"]["reason"][0]["name"]=="Stop loss"
    with sqlite3.connect(path) as db:
        db.execute("DELETE FROM study_quotes WHERE fill_id=1")
    db.close()
    with pytest.raises(ValueError,match="Missing fill evidence"):
        live_report(path)
    assert breakdown([])["total"]["mean"] is None


def test_replay_reconciles_all_breakdowns():
    frame = swing_frame([Bar(i*HOUR,100+i/10,102+i/10,99+i/10,101+i/10,5) for i in range(1,601)])
    report = replay({"BTCUSDT":frame},10)
    assert len(report["runs"])==7
    assert report["runs"][0]["normal"]["closed"]>0
    for run in report["runs"]:
        total = run["results"]["total"]
        assert total["count"]==run["normal"]["closed"]
        assert total["net"]==pytest.approx(total["gross"]-total["fees"]-total["friction"])
        for groups in run["results"]["groups"].values():
            assert sum(g["count"] for g in groups)==total["count"]
            assert sum(g["net"] for g in groups)==pytest.approx(total["net"])
    json.dumps(report,allow_nan=False)


def test_audit_route_is_read_only_and_scoped(tmp_path, monkeypatch):
    monkeypatch.setattr("server.main.LOSS_REPORT",tmp_path/"missing.json")
    async def check():
        app=create_app(tmp_path/"test.db",live=False)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://localhost") as c:
            assert (await c.get("/api/loss-audit")).json() is None
            assert (await c.get("/api/loss-audit?role=A")).status_code==503
            assert (await c.get("/api/loss-audit?role=other")).status_code==422
            assert (await c.post("/api/loss-audit")).status_code==405
    asyncio.run(check())
