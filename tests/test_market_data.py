import asyncio
from decimal import Decimal

import pytest

from server.book import Book
from server.engine import Engine
from server.market_data.binance import BinanceSession, OrderBook, RecoveryRequired, candle, contiguous, minute_flow, retry_delay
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


def test_verified_ten_level_depth_and_closed_delta(tmp_path):
    book = Book(tmp_path / "flow.sqlite3")
    engine = Engine(book, production=True)
    session = BinanceSession(engine)
    symbol = "BTCUSDT"
    session.sessions[symbol] = engine.sessions[symbol] = "OPEN"
    engine.status("Binance", "Connected")
    session.books[symbol] = OrderBook({"lastUpdateId":10,
        "bids":[[str(100-i),"2"] for i in range(12)],
        "asks":[[str(101+i),"1"] for i in range(12)]})
    session.closed[symbol,"1m"] = AT-120_000
    tick = dict(event(11,11), e="depthUpdate")
    session.process({"data":tick}, AT)
    depth = engine.snapshot(AT)["assets"][0]["liquidity"]
    assert depth["bid_depth"] == 1910 and depth["ask_depth"] == 1055
    assert depth["imbalance"] == pytest.approx(100*855/2965)
    assert depth["spread_bps"] == pytest.approx(20000/201)
    assert session.books[symbol].needs_refresh and depth["flow"] is None
    bar = dict(i="1m", t=AT-60_000, o="101", h="102", l="100", c="101", v="10", q="1010", Q="400", x=False)
    packet = {"data":{"s":symbol,"e":"kline","k":bar}}
    session.process(packet, AT)
    assert not engine.minute_flow
    bar["x"] = True
    session.process(packet, AT)
    assert engine.snapshot(AT)["assets"][0]["liquidity"]["flow"]["delta"] == -210
    assert all(minute_flow(dict(bar,Q=value)) is None for value in ("-1","NaN","1011","bad"))
    assert engine.snapshot(AT+5001)["assets"][0]["liquidity"] is None
    session.process({"data":dict(tick,U=12,u=12,E=AT+60000)}, AT+60000)
    assert engine.snapshot(AT+60000)["assets"][0]["liquidity"]["flow"] is None
    engine.status("Binance","Recovering")
    assert not engine.minute_flow and not engine.depth
    book.db.close()


def test_background_refresh_never_rewinds_or_publishes_rest_quotes(monkeypatch):
    session = BinanceSession(None)
    symbol = "BTCUSDT"
    initial = session.books[symbol] = order_book()
    quote = initial.apply(event(11,11), AT, AT)
    assert initial.depth(quote) is None
    snapshot = {"lastUpdateId":10, "bids":[["99","2"]], "asks":[["102","1"]]}

    async def get(*args, **kwargs):
        return snapshot

    monkeypatch.setattr("server.market_data.binance.get", get)
    asyncio.run(session.refresh_book(None, symbol))
    assert session.books[symbol] is initial and session.refresh_after[symbol] > 0
    snapshot["lastUpdateId"] = 12
    asyncio.run(session.refresh_book(None, symbol))
    fresh = session.books[symbol]
    assert fresh.apply(event(12,12), AT, AT) is None
    assert fresh.apply(event(13,13), AT, AT).bid == 99
    with pytest.raises(RecoveryRequired, match="sequence gap"):
        fresh.apply(event(16,16), AT, AT)
