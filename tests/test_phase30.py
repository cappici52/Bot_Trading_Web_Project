import sqlite3
import json
import pytest
from fastapi import Response
from starlette.requests import Request
import asyncio
import server.phase30 as p


def test_dashboard(tmp_path,monkeypatch):
    monkeypatch.setattr(p,"DB",tmp_path/"lab.sqlite")
    db = sqlite3.connect(p.DB)
    state = p.app.state
    t = 3000*p.WEEK+4*p.DAY
    monkeypatch.setattr(p,"now_ms",lambda:t)
    p.init(db,t)
    assert p.schedule(db,t)==(t,t//p.DAY,True,False)
    event = dict(e="24hrTicker",s=p.SYMBOL,E=t,L=1,b="5",B="2",a="6",A="2")
    q = p.decode(json.dumps(dict(data=event)),t)
    state.db,state.tick,state.signal,state.summary,state.failed = db,(q,t),None,p.summary(t),False
    assert asyncio.run(p.lab(Response()))["quote"]["ask"]==6
    state.tick = q,t-30000
    assert not asyncio.run(p.lab(Response()))["quote"]
    req = Request(dict(type="http",headers=[]))
    with pytest.raises(p.HTTPException):
        asyncio.run(p.pause(req,True))
    req = Request(dict(type="http",headers=[(b"origin",b"http://127.0.0.1:8793"),(b"x-lab",b"30")]))
    asyncio.run(p.pause(req,True))
    assert p.schedule(db,t)[0]==t+p.WEEK
    assert len(asyncio.run(p.lab(Response()))["journal"])==12
    db.close()
