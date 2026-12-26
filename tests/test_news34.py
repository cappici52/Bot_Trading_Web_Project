import asyncio
import sqlite3
import httpx
import pytest
from server.news34 import init,save,poll,MINUTE


def test_first_seen_and_late():
    db = sqlite3.connect(":memory:")
    init(db)
    t = 500*MINUTE
    item = dict(title="a",url="a",tag="other",published=t)
    save(db,"Fed",[item],t,30)
    save(db,"Fed",[item,dict(item,url="b")],t+MINUTE,30)
    save(db,"Fed",[dict(item,url="c")],t+61*MINUTE,30)
    with pytest.raises(ValueError):
        save(db,"Fed",[dict(item,url="d",published=t+1)],t,30)
    assert db.execute("select url,kind,seen from events order by url").fetchall()==[
        ("a","initial",t),("b","new",t+MINUTE),("c","late",t+61*MINUTE)]
    db.close()


def test_backoff_and_block():
    async def run():
        db = sqlite3.connect(":memory:")
        init(db)
        calls = []
        def mock(req):
            calls.append(req.url)
            return httpx.Response(429 if len(calls)==1 else 403,headers={"Retry-After":"7200"})
        async with httpx.AsyncClient(transport=httpx.MockTransport(mock)) as client:
            for name in ("ECB","Fed","ECB","Fed"):
                await poll(db,client,name)
        assert len(calls)==2
        assert db.execute("select state,due-checked from feeds order by source").fetchall()==[
            ("cooldown",7200000),("blocked",None)]
        db.close()
    asyncio.run(run())
