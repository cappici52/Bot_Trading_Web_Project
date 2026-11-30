import json
from datetime import UTC, datetime

import pytest

from server.alpaca import ALPACA_SOCKET, SYMBOLS, events, parse_event
from server.book import Book
from server.engine import Engine
from server.feeds import FeedError
from server.models import MINUTE


def test_iex_bars_never_replace_realtime_trade(tmp_path):
    book = Book(tmp_path / "iex.db")
    try:
        engine = Engine(book)
        at = 1_800_000_000_000
        stamp = datetime.fromtimestamp((at - MINUTE) / 1000, UTC).isoformat()
        parse_event(engine, {"T": "b", "S": "GLD", "t": stamp, "o": 100, "h": 102,
                             "l": 99, "c": 101, "v": 160}, at)
        assert engine.mark("GLD", at) is None
        assert book.bars("GLD", 1)[0].close == 101
        parse_event(engine, {"T": "t", "S": "GLD", "t": stamp, "p": 100}, at)
        assert engine.mark("GLD", at) is None
        live = datetime.fromtimestamp(at / 1000, UTC).isoformat()
        parse_event(engine, {"T": "t", "S": "GLD", "t": live, "p": 103}, at)
        assert engine.mark("GLD", at).price == 103
        assert {"AAPL", "GLD", "IAU"}.issubset(SYMBOLS)
        assert ALPACA_SOCKET.endswith("/v2/iex")
    finally:
        book.db.close()


def test_iex_entitlement_error_disables_retry_without_fallback():
    with pytest.raises(FeedError, match="409") as caught:
        events(json.dumps([{"T": "error", "code": 409}]))
    assert caught.value.permanent
