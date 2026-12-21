import asyncio
import json
import sqlite3

import httpx
import pytest

from server import forward_review as review
from server import phase15_start
from server.main import create_app

DAY = review.DAY


def test_partial_sells_do_not_inflate_trade_count():
    def fill(side,qty,pnl=None):
        return dict(side=side,symbol="BTCUSDT",quantity=qty,pnl=pnl,at=DAY)
    rows=[fill("BUY",10),fill("SELL",4,100000000),fill("BUY",1)]
    assert review.closed_rounds(rows)==[]
    assert review.closed_rounds(rows+[fill("SELL",7,-300000000)])[0]["net_pnl"]==-2
    with pytest.raises(ValueError):
        review.closed_rounds([fill("SELL",1)])


def test_review_freezes_checkpoints_and_retains_daily_weaknesses():
    decisions=[(i*DAY,("up","range","down")[i%3]) for i in range(101)]
    marks=[(i*DAY,100-i/5,100) for i in range(101)]
    fills=[]
    for i in range(100):
        for side in ("BUY","SELL"):
            fills.append(dict(side=side,at=i*DAY+5,symbol="SOLUSDT",quantity=1,
                              pnl=100000000 if i<30 else -100000000))
    early=review.review(0,100,marks[:31],decisions,fills,[])
    full=review.review(0,100,marks,decisions,fills,[70*DAY])
    assert early["days"][30]==full["days"][30]
    assert early["trades"][30]==full["trades"][30]
    assert early["days"][60] is None and early["trades"][50] is None
    assert full["trades"][30]["win"]==100 and full["trades"][100]["win"]==30
    assert full["days"][60]["level"]=="broader"
    assert full["days"][90]["level"]=="developing"
    assert {"behind","negative","drawdown","loss","uncertain","gaps"}<=set(full["daily"][0]["issues"])
    assert all(full["days"].values()) and all(full["trades"].values())
    json.dumps(full,allow_nan=False)


def test_calendar_alone_is_insufficient():
    result=review.review(0,100,[(0,100,100),(90*DAY,100,100)],[(0,"up")],[],[])
    assert not any(result["days"].values())
    assert result["daily"][0]["win"] is None and result["daily"][0]["level"]=="early"


def test_parallel_research_only_uses_closed_bars_after_decision(tmp_path):
    path=tmp_path/"research.db"
    step=4*review.HOUR
    decisions=[(step+1,dict(active=.5,fast=100.1,slow=100))]
    db=sqlite3.connect(path)
    with db:
        db.execute("CREATE TABLE market_candles(time,open,close,symbol,source,venue,currency,timeframe,closed)")
        for s in review.SYMBOLS:
            for i in (1,2,3):
                db.execute("INSERT INTO market_candles VALUES (?,?,?,?,?,?,?,?,1)",
                           (i*step,100,110 if i==2 else 10,s,review.SOURCE,review.VENUE,"USDT","4h"))
    db.close()
    result=review.challenger(path,decisions,3*step+1)
    assert result["bars"]==result["filtered"]==1
    assert result["baseline"]==pytest.approx(4.925) and result["candidate"]==0
    assert review.challenger(path,decisions,5*step)["baseline"] is None


def test_sign_in_uses_only_existing_database_and_loopback(tmp_path,monkeypatch):
    db=tmp_path/"data"/"phase15.sqlite3"
    monkeypatch.setattr(phase15_start,"ROOT",tmp_path)
    monkeypatch.setattr(phase15_start,"DB",db)
    monkeypatch.setenv("PAPER_DB","other.db")
    with pytest.raises(RuntimeError):
        phase15_start.start()
    for file in (db,tmp_path/"web/dist/index.html",*(db.parent/(db.name+".phase15")/(name+".sqlite3")
                for name in ("study","active","passive"))):
        file.parent.mkdir(parents=True,exist_ok=True)
        file.touch()
    calls=[]
    monkeypatch.setattr(phase15_start.socket.socket,"bind",lambda *args:None)
    monkeypatch.setattr(phase15_start.uvicorn,"run",lambda app,**kwargs:calls.append(kwargs))
    phase15_start.start()
    assert phase15_start.os.environ["PAPER_DB"]==str(db)
    assert calls[0]["host"]=="127.0.0.1" and calls[0]["port"]==8778


def test_review_read_only_endpoint(tmp_path):
    async def check():
        db=tmp_path/"test.sqlite3"
        app=create_app(db,live=True)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://localhost") as c:
            assert (await c.get("/api/forward-review")).json() is None
            db.with_suffix(".review.json").write_text('{"started":42}')
            assert (await c.get("/api/forward-review")).json()=={"started":42}
            assert (await c.post("/api/forward-review")).status_code==405
    asyncio.run(check())
