import asyncio

import httpx
import pytest

from server.main import create_app
from server.runtime import execution_lock


def test_desk_plan_is_read_only_and_does_not_reuse_failed_snapshots(tmp_path, monkeypatch):
    async def run():
        app = create_app(tmp_path / "desk.sqlite3", live=False)
        snapshot = dict(at=100, paused=False, symbols=["BTCUSDT"], queue=[],
                        scans={"BTCUSDT": {"valid": 110, "bars": [1]}}, journal=[1])
        replies = [httpx.Response(200, json=snapshot), httpx.Response(503)]
        original = httpx.AsyncClient.send

        async def send(client, request, **kwargs):
            if request.url.host == "localhost":
                return await original(client, request, **kwargs)
            assert str(request.url) == "http://127.0.0.1:8798/api/planner"
            assert request.method == "GET"
            response = replies.pop(0)
            response.request = request
            return response

        monkeypatch.setattr(httpx.AsyncClient, "send", send)
        async with app.router.lifespan_context(app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost",
        ) as client:
            response = await client.get("/api/desk-plan?paused=true")
            assert response.headers["cache-control"] == "no-store"
            assert response.json() == dict(at=100, paused=False, symbols=["BTCUSDT"], queue=[],
                                           scans={"BTCUSDT": {"valid": 110}})
            assert (await client.get("/api/desk-plan")).status_code == 503

    asyncio.run(run())


def test_execution_database_has_only_one_owner(tmp_path):
    database = tmp_path / "same.sqlite3"
    with execution_lock(database):
        with pytest.raises(RuntimeError, match="owns this database"), execution_lock(database):
            pass
    with execution_lock(database):
        pass


def test_health_and_local_origin_guards(tmp_path):
    async def run():
        app = create_app(tmp_path / "health.sqlite3", live=False)
        async with app.router.lifespan_context(app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost",
        ) as client:
            health = await client.get("/api/health")
            assert health.status_code == 200 and health.json()["paper_only"]
            assert "frame-ancestors 'none'" in health.headers["content-security-policy"]
            assert (await client.get("/api/stream", headers={"Sec-Fetch-Site": "cross-site"})).status_code == 403
            assert (await client.get("/api/health", headers={"Host": "example.com"})).status_code == 400
            schema = (await client.get("/openapi.json")).json()
            assert not any(path.startswith("/api/live") for path in schema["paths"])

    asyncio.run(run())


def test_journal_persists_without_trading(tmp_path):
    async def run():
        for first in [True, False]:
            app = create_app(tmp_path / "journal.sqlite3", live=False)
            async with app.router.lifespan_context(app), httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://localhost",
            ) as client:
                url = "/api/journal"
                if first:
                    for symbol, note in [("BTCUSDT", "  "), ("invalid", "note"), ("BTCUSDT", "a"*2001)]:
                        assert (await client.post(url, json={"symbol": symbol, "note": note})).status_code == 422
                    assert (await client.post(url, json={"symbol": "SOLUSDT", "note": " test "})).status_code == 201
                rows = (await client.get(url)).json()
                assert len(rows) == 1 and rows[0]["note"] == "test" and rows[0]["symbol"] == "SOLUSDT"
                assert not app.state.engine.book.fills()

    asyncio.run(run())
