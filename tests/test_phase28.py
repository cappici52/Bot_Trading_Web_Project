import asyncio
from fastapi import Response
import server.phase28 as center


def test_single_refresh(monkeypatch,tmp_path):
    calls = []
    def build():
        calls.append(1)
        return dict(at=center.now_ms())
    monkeypatch.setattr(center,"ROOT",tmp_path)
    monkeypatch.setattr(center,"news_monitor",lambda:asyncio.sleep(3600))
    monkeypatch.setattr(center,"research",build)
    async def check():
        async with center.lifespan(center.app):
            await asyncio.gather(*[center.center(Response()) for _ in range(4)])
    asyncio.run(check())
    assert len(calls)==1
    assert all(r.methods=={"GET"} for r in center.app.routes if getattr(r,"methods",None))
