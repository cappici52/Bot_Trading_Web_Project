from datetime import UTC, datetime
from decimal import Decimal

import pytest

from server.book import Book
from server.engine import Engine
from server.feeds import FeedError
from server.market_data.iex import ALPACA, CHANNELS, SOCKET, SYMBOLS, IEXState, events, oauth_token
from server.market_data.iex_calendar import equities_session


def ms(value):
    return int(datetime.fromisoformat(value).timestamp() * 1000)


def quote(at, condition="R", bid=99, ask=100):
    return {"T": "q", "S": "GLD", "t": datetime.fromtimestamp(at / 1000, UTC).isoformat(),
            "bp": bid, "ap": ask, "bs": 60, "as": 40,
            "bx": "V", "ax": "V", "c": [condition]}


def test_iex_calendar_observes_holidays_early_close_and_dst():
    assert equities_session("GLD", ms("2026-11-26T16:00:00Z")) == "CLOSED"
    assert equities_session("GLD", ms("2026-11-27T17:59:59Z")) == "OPEN"
    assert equities_session("GLD", ms("2026-11-27T18:00:00Z")) == "CLOSED"
    assert equities_session("GLD", ms("2026-06-22T13:30:00Z")) == "OPEN"
    assert equities_session("GLD", ms("2026-06-22T13:29:59Z")) == "CLOSED"
    assert equities_session("GLD", ms("2029-01-02T16:00:00Z")) == "UNKNOWN"


def test_iex_stays_closed_without_verified_scope_and_status_subscription():
    data = {"ALPACA_DATA_OAUTH_TOKEN": "fixture", "ALPACA_DATA_OAUTH_SCOPE": "trading data"}
    assert oauth_token(data) is None
    assert oauth_token({**data, "ALPACA_DATA_OAUTH_SCOPE": "data"}) == "fixture"
    assert oauth_token({"ALPACA_KEY_ID": "fixture", "ALPACA_SECRET_KEY": "fixture"}) is None
    assert SOCKET.endswith("/v2/iex")
    assert {"AAPL", "SPY", "GLD", "IAU"} == set(SYMBOLS) and "statuses" in CHANNELS
    with pytest.raises(FeedError, match="409") as rejected:
        events('[{"T":"error","code":409}]')
    assert rejected.value.permanent


def test_iex_daily_halt_and_stale_events_cannot_set_mark(tmp_path):
    book = Book(tmp_path / "iex.sqlite3")
    try:
        engine = Engine(book, production=True)
        engine.session_guards[ALPACA] = equities_session
        at = ms("2026-11-27T17:59:58Z")
        adapter = IEXState(engine)
        adapter.process(quote(at), at)
        assert engine.quote("GLD", at) is None
        adapter.recovered.add("GLD")
        adapter.process(quote(at - 20_000), at)
        assert engine.quote("GLD", at) is None
        adapter.process(quote(at), at)
        assert engine.quote("GLD", at).ask_size == Decimal(40)
        adapter.process(quote(at, bid=1), at)
        assert engine.quote("GLD", at).bid == Decimal(99)
        adapter.process({"T": "s", "S": "GLD", "z": "B", "sc": "2",
                         "t": "2026-11-27T17:59:58.100Z"}, at + 100)
        adapter.process(quote(at + 200), at + 200)
        assert engine.quote("GLD", at + 200) is None
        assert engine.market_session("GLD", at + 200) == "HALTED"
        adapter.process({"T": "s", "S": "GLD", "z": "B", "sc": "3",
                         "t": "2026-11-27T17:59:58.300Z"}, at + 300)
        adapter.process(quote(at + 400), at + 400)
        assert engine.quote("GLD", at + 400).bid == Decimal(99)
        assert engine.quote("GLD", at + 2000) is None
    finally:
        book.db.close()


def test_iex_candle_is_persisted_without_creating_a_quote(tmp_path):
    book = Book(tmp_path / "iex-candles.sqlite3")
    try:
        engine = Engine(book, production=True)
        state = IEXState(engine)
        stamp = "2026-11-27T17:58:00Z"
        state.process({"T": "b", "S": "GLD", "t": stamp, "o": 100, "h": 102, "l": 99, "c": 101, "v": 160},
                      ms(stamp) + 60_000)
        assert book.market_bars(ALPACA, "GLD", "1m", 1)[0].close == 101
        assert engine.quote("GLD", ms(stamp) + 60_000) is None
    finally:
        book.db.close()
