import asyncio
import os

import pytest

from server.book import Book
from server.engine import Engine, now_ms
from server.market_data.iex import ALPACA, SYMBOLS, oauth_token, run_iex
from server.market_data.iex_calendar import equities_session

pytestmark = pytest.mark.skipif(os.getenv("PAPER_LIVE_IEX") != "1", reason="optional authenticated IEX smoke")


def test_free_iex_history_and_quote_without_orders(tmp_path):
    token = oauth_token(os.environ)
    if not token:
        pytest.skip("No authorized data-only token available")
    if equities_session("GLD", now_ms()) != "OPEN":
        pytest.skip("IEX regular session is closed")

    async def run():
        book = Book(tmp_path / "iex-live.sqlite3")
        engine = Engine(book, production=True)
        engine.session_guards[ALPACA] = equities_session
        worker = asyncio.create_task(run_iex(engine, token))
        try:
            async with asyncio.timeout(75):
                while not any(engine.quote(symbol, now_ms()) for symbol in SYMBOLS):
                    if worker.done():
                        pytest.fail(f"IEX unavailable: {engine.feeds[ALPACA]}")
                    await asyncio.sleep(0.3)
            assert engine.entitlements[ALPACA] == "IEX_BASIC"
            assert not engine.paper.history()
            assert not engine.paper.snapshot(now_ms())[2]
        finally:
            worker.cancel()
            await asyncio.gather(worker, return_exceptions=True)
            book.db.close()

    asyncio.run(run())
