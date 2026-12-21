import asyncio
from decimal import Decimal

import httpx
import pytest

from server.book import Book
from server.engine import Engine
from server.main import create_app
from server.market_data.types import INTERVALS, QUOTE_TTL_MS, Quote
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
    assert engine.bot_mode == "PAUSED"
    engine.bot_mode = "RUNNING"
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

def test_trade_plan_uses_order_sizing_and_withdraws_stale_or_blocked_entries(tmp_path):
    engine = start(tmp_path / "desk.sqlite3")
    try:
        engine.configure(Settings(latency_ms=0))
        tick(engine, 0)
        hour = INTERVALS["1h"]
        signal = engine.signals[SYMBOL] = {"action": "BUY", "data_quality": "OK", "timeframe": "1h",
                                          "time": AT // hour * hour - hour}

        def plan(offset=0):
            return next(asset["trade_plan"] for asset in engine.snapshot(AT + offset)["assets"]
                        if asset["symbol"] == SYMBOL)

        engine.bot_mode = "PAUSED"
        writes = engine.book.db.total_changes
        preview = plan()
        assert engine.book.db.total_changes == writes
        assert preview["action"] == "BUY"
        assert preview["entry"] == 100.03
        assert preview["stop_loss"] == pytest.approx(98.0294)
        assert preview["take_profit"] == pytest.approx(104.0312)
        assert preview["total"] == pytest.approx(preview["entry"] * preview["quantity"] * 1.001)
        assert preview["net_at_stop"] == pytest.approx(97.99 * preview["quantity"] * .999 - preview["total"])
        assert preview["net_at_target"] == pytest.approx(103.99 * preview["quantity"] * .999 - preview["total"])
        assert preview["expires_at"] == AT + QUOTE_TTL_MS
        signal["time"] -= hour
        stale_signal = plan()
        assert stale_signal["action"] == "WAIT"
        assert "entry" not in stale_signal
        signal["time"] += hour
        signal["action"] = "HOLD"
        assert plan()["action"] == "WAIT"
        signal["action"] = "BUY"
        assert plan(QUOTE_TTL_MS + 1)["action"] == "WAIT"
        tick(engine, 0, event_offset=-QUOTE_TTL_MS-1)
        assert plan()["action"] == "WAIT"
        tick(engine, 0)

        engine.bot_mode = "RUNNING"
        order = engine.paper.submit(SYMBOL, "BUY", "MARKET", None, None, "plan-buy", AT, "Manual paper order")
        assert order["quantity"] == preview["quantity"]
        assert plan()["action"] == "WAIT"
        tick(engine, 10)
        held = plan(10)
        assert held["action"] == "HOLD"
        assert held["entry"] == preview["entry"]
        signal["action"] = "SELL"
        exit_plan = plan(10)
        assert exit_plan["action"] == "SELL"
        assert exit_plan["sell_price"] == 98.97
        assert exit_plan["sell_quantity"] == order["quantity"]
        engine.halt(True)
        assert plan(10)["reason"] == "Emergency stop is active."
    finally:
        engine.book.db.close()


def test_bot_round_trip_evidence_groups_partial_fills_and_ignores_manual_exits(tmp_path):
    from server.plan_review import history

    engine = start(tmp_path/"evidence.db")
    try:
        engine.configure(Settings(latency_ms=0,slippage_bps=0,fee_bps=0))
        hour = INTERVALS["1h"]
        anchor = AT-hour
        tick(engine,0)
        signal = dict(symbol=SYMBOL, timeframe="1h",time=anchor,recorded_at=AT,regime="Trending",
                      action="BUY",model_version="v1",risk_checks={"passed":True})
        engine.decisions.store("Binance",signal,"trend")
        def review():
            return history(engine.book.db,SYMBOL,"trend","v1","Trending")
        engine.paper.submit(SYMBOL,"BUY","MARKET",Decimal(2),None,f"swing:{SYMBOL}:1h:{anchor}",AT,"trend")
        tick(engine,1,size="10")
        tick(engine,2,size="10")
        assert not review()["count"]
        engine.paper.submit(SYMBOL,"SELL","MARKET",None,None,f"protect:{SYMBOL}:3:3",AT+2,"Take profit")
        tick(engine,3,bid="102",ask="103",size="10")
        assert not review()["count"]
        tick(engine,4,bid="102",ask="103",size="10")
        assert review()==dict(count=1,wins=1,losses=0,mean=4.,ci=None,days=1)
        assert not history(engine.book.db,SYMBOL,"trend","v1","Ranging")["count"]
        assert not history(engine.book.db,SYMBOL,"trend","v2","Trending")["count"]
        signal.update(time=anchor+hour,recorded_at=AT+5)
        engine.decisions.store("Binance",signal,"trend")
        tick(engine,5)
        engine.paper.submit(SYMBOL,"BUY","MARKET",Decimal(2),None,f"swing:{SYMBOL}:1h:{anchor+hour}",AT+5,"trend")
        tick(engine,6)
        place(engine,"manual",side="SELL",offset=6)
        tick(engine,7)
        assert review()["count"] == 1
    finally:
        engine.book.db.close()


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
        book.db.execute("INSERT INTO positions VALUES ('BTCUSDT',0.5,100,0.1,100)")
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


def test_pause_preserves_protection_and_kill_blocks_fills(tmp_path):
    engine = start(tmp_path / "risk.db")
    try:
        engine.configure(Settings(slippage_bps=0, latency_ms=100))
        tick(engine, 0)
        buy = place(engine, "first")
        tick(engine, 100)
        assert engine.paper.order(buy["id"])["status"] == "FILLED"
        engine.set_bot("PAUSED", AT + 100)
        with pytest.raises(ValueError, match="paused"):
            place(engine, "blocked", offset=101)
        tick(engine, 200, bid="95", ask="96")
        stop = engine.paper.history()[0]
        assert stop["reason"] == "Stop loss" and stop["status"] == "PENDING"
        engine.halt(True)
        tick(engine, 400, bid="94", ask="95")
        assert engine.paper.order(stop["id"])["status"] == "PENDING"
        assert engine.paper.position(SYMBOL)
        engine.halt(False)
        assert engine.bot_mode == "PAUSED"
        tick(engine, 500, bid="94", ask="95")
        assert engine.paper.order(stop["id"])["status"] == "FILLED"
    finally:
        engine.book.db.close()


def test_daily_loss_and_stop_distance_are_enforced(tmp_path):
    engine = start(tmp_path / "daily.db")
    try:
        engine.configure(Settings(slippage_bps=0, latency_ms=0, daily_loss_pct=0.1))
        tick(engine, 0)
        with pytest.raises(ValueError, match="cash or risk"):
            place(engine, "too-large", quantity="50")
        place(engine, "valid", quantity="5")
        tick(engine, 1)
        tick(engine, 2, bid="97", ask="98")
        assert engine.paper.risk.entry(SYMBOL, engine.quote(SYMBOL, AT + 2),
                                       engine.paper.value("USDT", AT + 2), AT + 2) == "Daily loss limit reached."
    finally:
        engine.book.db.close()


def test_order_expiration_releases_reserve_and_records_verified_equity(tmp_path):
    engine = start(tmp_path / "expiry.db")
    try:
        tick(engine, 0)
        order = place(engine, "expires")
        assert engine.paper.reserved("USDT") > 0
        engine.paper.expire(AT + 60_000)
        assert engine.paper.order(order["id"])["status"] == "CANCELLED"
        assert engine.paper.reserved("USDT") == 0
        assert engine.paper.equity_history("USDT", 10) == [{"time": AT, "equity": 10_000.0, "drawdown_pct": 0.0}]
        assert not engine.paper.equity_history("USD", 10)
    finally:
        engine.book.db.close()


def test_concurrent_requests_cannot_duplicate_order(tmp_path, monkeypatch):
    async def feed(_):
        await asyncio.Future()

    async def run():
        app = create_app(tmp_path / "api.sqlite3", live=True)
        async with app.router.lifespan_context(app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost"
        ) as client:
            engine = app.state.engine
            engine.status("Binance", "Connected")
            engine.sessions[SYMBOL] = "OPEN"
            engine.instrument_rules[SYMBOL] = {
                "LOT_SIZE": {"minQty": "0.01", "maxQty": "10000", "stepSize": "0.01"},
                "PRICE_FILTER": {"tickSize": "0.01"},
                "MIN_NOTIONAL": {"minNotional": "5"},
            }
            from server.engine import now_ms

            tick(engine, now_ms() - AT)
            assert (await client.post("/api/paper/bot/start")).status_code == 200
            payload = {"symbol": SYMBOL, "side": "BUY", "quantity": "2", "request_key": "same-request-key-123"}
            responses = await asyncio.gather(*(
                client.post("/api/paper/orders", json=payload) for _ in range(4)
            ))
            assert all(response.status_code == 202 for response in responses)
            assert len({response.json()["id"] for response in responses}) == 1
            assert len(engine.paper.history()) == 1

    monkeypatch.setattr("server.main.run_binance", feed)
    asyncio.run(run())
