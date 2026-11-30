import asyncio
from types import SimpleNamespace

from server.book import Book
from server.engine import Engine, now_ms
from server.feeds import BINANCE, FeedError, reconnect
from server.models import Tick


def test_reconnect_clears_marks_and_respects_history_cooldown(tmp_path, monkeypatch):
    waits = []
    attempts = 0
    warmups = 0
    book = Book(tmp_path / "reconnect.db")
    engine = Engine(book)

    async def sleep(delay):
        waits.append(delay)
        assert engine.mark("BTCUSDT", now_ms()) is None
        await asyncio.sleep(0)

    async def session(ready):
        nonlocal attempts
        attempts += 1
        ready()
        if attempts == 2:
            raise FeedError("Provider access unavailable", permanent=True)
        at = now_ms()
        engine.on_tick(Tick("BTCUSDT", at, 100), at)
        assert engine.mark("BTCUSDT", at)

    async def history():
        nonlocal warmups
        warmups += 1

    monkeypatch.setattr("server.feeds.asyncio", SimpleNamespace(
        sleep=sleep, create_task=asyncio.create_task, gather=asyncio.gather,
    ))
    try:
        asyncio.run(reconnect(engine, BINANCE, session, history))
        assert waits == [2]
        assert attempts == 2
        assert warmups == 1
        assert engine.feeds[BINANCE] == "Provider access unavailable"
    finally:
        book.db.close()
