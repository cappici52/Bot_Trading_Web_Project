from decimal import Decimal

import pytest

from server.book import Book
from server.engine import Engine
from server.market_data.binance import OrderBook, RecoveryRequired, candle, contiguous, retry_delay
from server.market_data.types import QUOTE_TTL_MS

AT = 1_800_000_000_000


def order_book():
    return OrderBook({"lastUpdateId": 10, "bids": [["100", "2"], ["99", "4"]],
                      "asks": [["101", "3"], ["102", "4"]]})


def event(first, final, at=AT, bids=None):
    return {"E": at, "s": "BTCUSDT", "U": first, "u": final, "b": bids or [], "a": []}


def test_depth_sequence_and_timestamp():
    book = order_book()
    assert book.apply(event(9, 10), AT, AT) is None
    quote = book.apply(event(10, 11, bids=[["100", "0"]]), AT, AT)
    assert (quote.bid, quote.bid_size, quote.ask, quote.ask_size) == (99, 4, 101, 3)
    assert (quote.event_time, quote.received_at, quote.sequence) == (AT, AT, 11)
    assert book.apply(event(11, 11), AT, AT) is None
    with pytest.raises(RecoveryRequired, match="sequence gap"):
        book.apply(event(13, 13), AT, AT)
    with pytest.raises(RecoveryRequired, match="stale"):
        book.apply(event(12, 12, AT - QUOTE_TTL_MS - 1), AT, AT)


def test_market_candles_store_venue_timeframe_and_deduplicate(tmp_path):
    book = Book(tmp_path / "candles.sqlite3")
    try:
        bar = candle(AT, (100, 120, 90, 115, 30), "1h")
        for at in (AT + 3_600_000, AT + 3_700_000):
            book.save_market_bars("Binance", "Binance Spot", "USDT", "BTCUSDT", "1h", [bar], at)
        assert book.market_bars("Binance", "BTCUSDT", "1h", 10) == [bar]
        assert book.market_bars("Binance", "BTCUSDT", "1m", 10) == []
        assert not contiguous([60_000, 180_000], 60_000, 180_000)
        assert not contiguous([60_000, 120_000], 60_000, 180_000)
        assert retry_delay("37") == 37
    finally:
        book.db.close()


def test_feed_state_expires_and_clears_on_disconnect(tmp_path):
    book = Book(tmp_path / "quotes.sqlite3")
    try:
        engine = Engine(book, production=True)
        engine.status("Binance", "Connected")
        engine.sessions["BTCUSDT"] = "OPEN"
        quote = order_book().apply(event(11, 11), AT, AT)
        engine.on_quote(quote)
        assert engine.quote("BTCUSDT", AT).bid == Decimal(100)
        assert engine.snapshot(AT)["assets"][0]["feed_state"] == "REALTIME"
        assert engine.snapshot(AT + QUOTE_TTL_MS + 1)["assets"][0]["feed_state"] == "STALE"
        engine.status("Binance", "Disconnected · reconnecting")
        assert engine.quote("BTCUSDT", AT) is None
    finally:
        book.db.close()
