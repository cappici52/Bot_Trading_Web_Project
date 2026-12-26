import asyncio
from fastapi import HTTPException
import pytest
from starlette.requests import Request
from server.live35 import Observer,Book,create,pause,active,confirmation


def test_restart_pause_and_origin(tmp_path):
    book = Book(tmp_path/"lab.sqlite")
    o = Observer(book)
    assert o.engine.paper is None
    p = dict(action="WAIT_CONFIRM",bar=1,created=1,score=80,style="day")
    create(book.db,"BTCUSDT",p)
    other = Observer(book)
    assert not active(book.db)
    assert other.snapshot(0)["stats"][0]["gaps"]==1
    other.pause(True)
    assert not create(book.db,"BTCUSDT",dict(p,bar=2))
    assert Observer(book).paused
    with pytest.raises(HTTPException):
        asyncio.run(pause(Request(dict(type="http",headers=[])),False))
    assert not book.db.execute("select * from fills").fetchall()
    book.db.close()


def test_conflict_and_zone():
    plan = dict(zone=[9,10],entry=10,style="day")
    view = dict(style="day",news="quiet",state="range",blocks=[],tf={"5m":True,"15m":True})
    assert confirmation(plan,view,10)=="yes"
    assert confirmation(plan,view,11)=="wait"
    assert confirmation(plan,dict(view,news="recent"),10)=="cancel"
    assert confirmation(plan,dict(view,blocks=["flow"]),10)=="wait"
