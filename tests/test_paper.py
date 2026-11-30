from decimal import Decimal

import pytest

from server.book import Book
from server.engine import Engine
from server.market_data.types import Quote
from server.models import Settings
from server.paper.ledger import SCALE

AT = 1_800_000_000_000
SYMBOL = "BTCUSDT"


def tick(engine, offset, *, bid="99", ask="100", size="100", sequence=None, event_offset=None):
    at = AT + offset
    event = at if event_offset is None else AT + event_offset
    quote = Quote(SYMBOL, "Binance", "Binance Spot", "USDT", event, at,
                  offset if sequence is None else sequence,
                  Decimal(bid), Decimal(size), Decimal(ask), Decimal(size))
    engine.on_quote(quote, at)


def start(path):
    book = Book(path)
    engine = Engine(book, production=True)
    engine.status("Binance", "Connected")
    engine.sessions[SYMBOL] = "OPEN"
    engine.instrument_rules[SYMBOL] = {
        "LOT_SIZE": {"minQty": "0.01", "maxQty": "10000", "stepSize": "0.01"},
        "PRICE_FILTER": {"tickSize": "0.01"},
        "MIN_NOTIONAL": {"minNotional": "5"},
    }
    return engine


def place(engine, key, *, side="BUY", kind="MARKET", quantity="2", limit=None, offset=0):
    return engine.paper.submit(SYMBOL, side, kind, Decimal(quantity), Decimal(limit) if limit else None,
                               key, AT + offset, "Manual paper order")


def test_quote_latency_order_idempotency_and_fixed_point_fees(tmp_path):
    engine = start(tmp_path / "desk.sqlite3")
    try:
        engine.configure(Settings(slippage_bps=0, fee_bps=10, latency_ms=100))
        tick(engine, 0)
        buy = place(engine, "buy-one")
        assert place(engine, "buy-one")["id"] == buy["id"]
        with pytest.raises(ValueError, match="Idempotency"):
            place(engine, "buy-one", quantity="3")
        tick(engine, 101, event_offset=99)
        assert engine.paper.order(buy["id"])["status"] == "PENDING"
        tick(engine, 102)
        assert engine.paper.order(buy["id"])["status"] == "FILLED"
        assert engine.paper.account("USDT")["cash"] == 979_980_000_000
        assert engine.paper.position(SYMBOL)["quantity"] == 2 * SCALE
        sell = place(engine, "sell-one", side="SELL", offset=103)
        tick(engine, 203, bid="105", ask="107")
        assert engine.paper.order(sell["id"])["status"] == "FILLED"
        _, _, fills = engine.paper.snapshot(AT + 203)
        assert fills[0]["price"] == 105
        assert fills[0]["pnl"] == pytest.approx(9.59)
        assert fills[1]["price"] == 100
    finally:
        engine.book.db.close()


def test_limit_touch_partial_and_cancel(tmp_path):
    engine = start(tmp_path / "desk.sqlite3")
    try:
        engine.configure(Settings(slippage_bps=0, latency_ms=0))
        tick(engine, 0)
        order = place(engine, "limit", kind="LIMIT", limit="100")
        tick(engine, 1)
        assert engine.paper.order(order["id"])["status"] == "PENDING"
        tick(engine, 2, bid="98", ask="99", size="5")
        assert engine.paper.order(order["id"])["remaining"] == 1.5
        tick(engine, 2, bid="98", ask="99", size="5")
        assert engine.paper.order(order["id"])["remaining"] == 1.5
        assert engine.paper.cancel(order["id"])["status"] == "CANCELLED"
        assert engine.paper.reserved("USDT") == 0
    finally:
        engine.book.db.close()


def test_restart_reconciles_legacy_and_pending_without_replay(tmp_path):
    path = tmp_path / "desk.sqlite3"
    book = Book(path)
    with book.db:
        book.db.execute("UPDATE accounts SET cash=9000.67 WHERE currency='USDT'")
        book.db.execute("INSERT INTO positions VALUES ('BTCUSDT',0.5,100,0.1,110)")
    book.db.close()
    engine = start(path)
    try:
        tick(engine, 0)
        order = place(engine, "pending", side="SELL", quantity="0.5")
        assert engine.paper.account("USDT")["cash"] == 900_067_000_000
    finally:
        engine.book.db.close()
    reopened = start(path)
    try:
        assert reopened.paper.order(order["id"])["terminal_reason"] == "Restart reconciliation"
        tick(reopened, 300)
        assert reopened.paper.position(SYMBOL)["quantity"] == SCALE // 2
        assert not reopened.paper.snapshot(AT + 300)[2]
        with pytest.raises(ValueError, match="fresh"):
            place(reopened, "stale", offset=6000)
    finally:
        reopened.book.db.close()
