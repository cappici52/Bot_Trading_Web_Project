import asyncio
from fastapi import Response
import server.phase29 as service


def test_no_orders(monkeypatch,tmp_path):
    monkeypatch.setattr(service,"ROOT",tmp_path)
    monkeypatch.setattr(service,"run",lambda:dict(panels={"future":{}},passed=[]))
    monkeypatch.setattr(service,"report",lambda:dict(events=False))
    async def check():
        async with service.lifespan(service.app):
            await asyncio.sleep(.1)
            assert not service.exposure(Response())["journal"]
            assert not (await service.gaps(Response()))["events"]
    asyncio.run(check())
    assert all(r.methods=={"GET"} for r in service.app.routes if getattr(r,"methods",None))
