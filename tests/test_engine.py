import asyncio

import httpx
import pytest

from server.book import Book
from server.engine import Engine, now_ms
from server.feeds import parse_binance
from server.main import create_app
from server.models import MINUTE, Bar, Settings, Tick

SYMBOL = "BTCUSDT"
AT = 1_800_000_000_000


@pytest.fixture
def engine(tmp_path):
    book = Book(tmp_path / "paper.db")
    yield Engine(book)
    book.db.close()


def market(engine, price=100, offset=0, symbol=SYMBOL):
    engine.on_tick(Tick(symbol, AT + offset, price), AT + offset)


def test_binance_uses_only_fresh_trade_events(engine):
    trade = {"data": {"s": SYMBOL, "e": "trade", "p": "100", "T": AT - 16_000}}
    parse_binance(engine, trade, AT)
    assert engine.snapshot(AT)["assets"][0]["price"] is None
    trade["data"]["T"] = AT
    parse_binance(engine, trade, AT)
    assert engine.snapshot(AT)["assets"][0]["price"] == 100
    bar = {"data": {"s": SYMBOL, "e": "kline", "k": {
        "t": AT - MINUTE, "o": "200", "h": "201", "l": "199", "c": "201", "v": "10", "x": True,
    }}}
    parse_binance(engine, bar, AT)
    assert engine.book.bars(SYMBOL, 1)[0].close == 201
    assert engine.snapshot(AT)["assets"][0]["price"] == 100
    assert engine.snapshot(AT + 15_001)["assets"][0]["price"] is None
    engine.status("Binance", "Disconnected")
    assert engine.mark(SYMBOL, AT) is None


def test_latency_costs_protective_exit_and_persistence(engine, tmp_path):
    engine.configure(Settings(usdt_capital=2000, latency_ms=250))
    market(engine)
    engine.queue(SYMBOL, "BUY", "Manual", AT)
    market(engine, 100, 249)
    assert not engine.book.positions()
    market(engine, 102, 250)
    fill = engine.book.fills()[0]
    assert fill["price"] == pytest.approx(102.051)
    assert fill["fee"] == pytest.approx(0.2)
    assert fill["friction"] > 0
    reopened = Book(tmp_path / "paper.db")
    try:
        assert reopened.settings.usdt_capital == 2000
        assert reopened.positions()[0]["entry"] == fill["price"]
        assert reopened.accounts()[0]["cash"] == pytest.approx(1799.8)
        assert reopened.fills() == engine.book.fills()
    finally:
        reopened.db.close()
    market(engine, 101, 300)
    market(engine, 98, 400)
    market(engine, 97, 650)
    fill = engine.book.fills()[0]
    assert fill["reason"] == "Stop loss"
    assert fill["pnl"] < 0
    assert not engine.book.positions()


def test_kill_switch_cancels_and_survives_restart(engine, tmp_path):
    market(engine)
    engine.queue(SYMBOL, "BUY", "Manual", AT)
    engine.halt(True)
    market(engine, 100, 500)
    assert not engine.book.fills()
    reopened = Book(tmp_path / "paper.db")
    try:
        assert Engine(reopened).halted
    finally:
        reopened.db.close()
    with pytest.raises(ValueError, match="Emergency stop"):
        engine.queue(SYMBOL, "BUY", "Manual", AT + 500)


def test_risk_breaker_and_stale_other_position(engine):
    engine.configure(Settings(max_drawdown_pct=1, fee_bps=0, spread_bps=0, slippage_bps=0))
    market(engine)
    engine.queue(SYMBOL, "BUY", "Manual", AT)
    market(engine, offset=250)
    market(engine, offset=16_000, symbol="ETHUSDT")
    with pytest.raises(ValueError, match="No buying capacity"):
        engine.queue("ETHUSDT", "BUY", "Manual", AT + 16_000)
    market(engine, offset=16_250, symbol="ETHUSDT")
    assert len(engine.book.fills()) == 1
    assert engine.snapshot(AT + 16_250)["accounts"][0]["equity"] is None
    market(engine, 80, 16_500)
    assert engine.book.accounts()[0]["risk_halted"]
    market(engine, 80, 16_800)
    assert engine.book.fills()[0]["side"] == "SELL"


def test_closed_bar_runs_algorithm_and_skips_gapped_warmup(engine):
    bars = [Bar(AT + i * MINUTE, 100, 100, 100, 100, 2) for i in range(80)]
    engine.book.save_bars(SYMBOL, bars[:-1], historical=True)
    engine.on_bar(SYMBOL, bars[-1], AT + 80 * MINUTE)
    assert engine.signals[SYMBOL]["regime"] == "Ranging"
    later = Bar(AT + 81 * MINUTE, 100, 100, 100, 100, 2)
    engine.on_bar(SYMBOL, later, AT + 82 * MINUTE)
    assert engine.signals[SYMBOL]["regime"] == "Warm-up"


def test_auto_signals_turn_into_paper_orders(engine, monkeypatch):
    engine.configure(Settings(auto_trade=True, latency_ms=250))
    actions = iter(["BUY", "HOLD", "SELL"])
    monkeypatch.setattr("server.engine.latest", lambda bars, strategy: {"action": next(actions)})
    for offset in (0, MINUTE, 2 * MINUTE):
        market(engine, offset=offset)
        engine.on_bar(SYMBOL, Bar(AT + offset - MINUTE, 100, 100, 100, 100, 2), AT + offset)
        market(engine, offset=offset + 250)
    assert [fill["side"] for fill in engine.book.fills()] == ["SELL", "BUY"]


def test_api_local_controls_and_unavailable_asset(tmp_path):
    async def run():
        app = create_app(tmp_path / "api.db", live=False)
        async with app.router.lifespan_context(app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost"
        ) as client:
            assert (await client.get("/api/state")).status_code == 200
            assert (await client.post("/api/halt", json={"halted": True},
                                      headers={"Origin": "https://example.com"})).status_code == 403
            assert (await client.post("/api/orders", json={"symbol": "XAU/USD", "side": "BUY"})).status_code == 409
            assert (await client.post("/api/orders", json={"symbol": SYMBOL, "side": "SHORT"})).status_code == 422
            assert (await client.put("/api/settings", json={"usdt_capital": 500})).status_code == 200
            assert (await client.get("/api/state")).json()["accounts"][0]["cash"] == 500
            at = now_ms()
            app.state.engine.on_tick(Tick(SYMBOL, at, 100), at)
            assert (await client.post("/api/orders", json={"symbol": SYMBOL, "side": "BUY"})).status_code == 202
            assert (await client.post("/api/backtest", json={"symbol": SYMBOL})).status_code == 422

    asyncio.run(run())

