import asyncio
import os
from decimal import Decimal

import pytest

from server.book import Book
from server.engine import Engine, now_ms
from server.market_data.binance import run_binance
from server.market_data.types import LIVE_INTERVALS

pytestmark = pytest.mark.skipif(os.getenv("PAPER_LIVE_SMOKE") != "1", reason="real public network; opt-in only")


def test_public_binance_depth_and_candles(tmp_path):
    async def run():
        book = Book(tmp_path / "public-feed.sqlite3")
        engine = Engine(book, production=True)
        worker = asyncio.create_task(run_binance(engine))
        symbols = ("BTCUSDT", "ETHUSDT")
        try:
            async with asyncio.timeout(45):
                while not all(engine.quote(symbol, now_ms()) for symbol in symbols):
                    await asyncio.sleep(0.25)
            for symbol in symbols:
                quote = engine.quote(symbol, now_ms())
                assert quote.venue == "Binance Spot"
                assert 0 < quote.bid < quote.ask and quote.bid_size > 0 and quote.ask_size > 0
                assert quote.event_time > 0 and quote.received_at > 0
                for timeframe in LIVE_INTERVALS:
                    assert len(book.market_bars("Binance", symbol, timeframe, 100)) == 100
            assert book.fills() == []
            assert engine.bot_mode == "PAUSED"
            engine.set_bot("RUNNING", now_ms())
            for side in ("BUY", "SELL"):
                order = engine.paper.submit("BTCUSDT", side, "MARKET", Decimal("0.00020"), None,
                                            f"live-smoke-{side}", now_ms(), "Isolated paper smoke")
                async with asyncio.timeout(25):
                    while engine.paper.order(order["id"])["status"] != "FILLED":
                        await asyncio.sleep(0.25)
            _, positions, fills = engine.paper.snapshot(now_ms())
            assert not positions
            assert [fill["side"] for fill in fills[:2]] == ["SELL", "BUY"]
        finally:
            worker.cancel()
            await asyncio.gather(worker, return_exceptions=True)
            book.db.close()

    asyncio.run(run())
