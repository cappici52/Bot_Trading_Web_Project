import asyncio

import httpx

from server.phase16 import create_app
from server.horizon_report import performance


def test_local_emergency_control_and_unavailable(tmp_path):
    async def test():
        app = create_app(tmp_path,live=False)
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://127.0.0.1:8779") as api:
                state = (await api.get("/api/horizons")).json()
                assert state["paper_only"] and not state["fresh"]
                assert len(state["rows"])==6 and all(r["rank"] is None for r in state["rows"])
                assert (await api.post("/api/horizons/halt")).status_code==403
                headers = {"origin":"http://127.0.0.1:8779","x-paper-desk":"phase16"}
                assert (await api.post("/api/horizons/halt",headers=headers)).json()["halted"]
                assert not (await api.post("/api/horizons/resume",headers=headers)).json()["halted"]
    asyncio.run(test())


def test_metrics_do_not_count_partial_sales():
    def fill(side,qty,pnl):
        return dict(at=10,symbol="BTCUSDT",side=side,quantity=qty,pnl=pnl,reason="timeout")
    fills = [fill("BUY",2,None),fill("SELL",1,-100000000)]
    assert performance([],fills,100)["count"]==0
    stats = performance([(1,9000),(2,10000)],fills+[fill("SELL",1,-100000000)],100)
    assert stats["mean"]==-2 and round(stats["dd"])==10 and stats["interval"] is None
