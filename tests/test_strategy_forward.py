from contextlib import ExitStack
from decimal import Decimal

import pytest

from server.engine import now_ms
from server.market_data.binance import SOURCE, SYMBOLS, VENUE
from server.market_data.types import QUOTE_TTL_MS, Quote
from server.models import Bar
from server.strategy_forward import HOUR, ForwardStudy, report


def test_forward_study_shares_quotes_and_keeps_audited_ledgers_separate(tmp_path, monkeypatch):
    at = now_ms()
    candle = at // HOUR * HOUR - HOUR
    bars = [Bar(candle + index * HOUR, price, price + 2, price - 2, price, 100)
            for index in range(-249, 1) for price in [100 + index * .01]]
    symbol = SYMBOLS[0]
    with ExitStack() as books:
        study = ForwardStudy(tmp_path, books)
        study.started_at = candle
        study.book.save_market_bars(SOURCE, VENUE, "USDT", symbol, "1h", bars, at)
        study.status(SOURCE, "Connected")
        for item in SYMBOLS:
            study.sessions[item] = "OPEN"
        study.instrument_rules[symbol] = {
            "LOT_SIZE": {"minQty": ".01", "maxQty": "10000", "stepSize": ".01"},
            "PRICE_FILTER": {"tickSize": ".01"}, "MIN_NOTIONAL": {"minNotional": "5"},
        }
        monkeypatch.setattr("server.strategy_forward.decide", lambda *_: ("BUY", "Trending", []))

        def quote(item, offset, seq, bid="99.98", ask="100.00"):
            current = at + offset
            value = Quote(item, SOURCE, VENUE, "USDT", current, current, seq,
                          Decimal(bid), Decimal(1_000), Decimal(ask), Decimal(1_000))
            study.on_quote(value, current)

        quote(symbol, 0, 1)
        assert all(not arm.paper.open_orders() for arm in study.arms.values())
        study.live_candles[symbol, "1h"] = candle
        quote(symbol, 0, 2)
        assert all(len(arm.paper.open_orders()) == 1 for arm in study.arms.values())
        study.signal(symbol, candle, at)
        assert study.book.db.execute("SELECT count(*) FROM study_signals").fetchone()[0] == 1
        quote(symbol, 100, 3)
        assert all(not arm.paper.position(symbol) for arm in study.arms.values())
        quote(symbol, 300, 4, "99.99", "100.01")
        for name, arm in study.arms.items():
            assert arm.paper.position(symbol)
            evidence = arm.book.db.execute("SELECT sequence,bid,ask FROM study_quotes ORDER BY id").fetchall()
            assert [tuple(row) for row in evidence] == [(2, "99.98", "100.00"), (4, "99.99", "100.01")]
        assert not study.book.fills()
        for item in SYMBOLS[1:]:
            quote(item, 300, 1)
        study.publish(at + 300)
        running = report(tmp_path, at + 300)
        assert running["fresh_quotes"] and running["signals_recorded"] == 1
        assert running["arms"]["candidate"]["average_fill_delay_ms"] == 300
        assert running["arms"]["candidate"]["costs"]["move_after_submit"] > 0
        assert running["arms"]["higher_costs"]["costs"]["fees"] > running["arms"]["candidate"]["costs"]["fees"]
        assert not running["eligible_for_further_research"]
        assert not report(tmp_path, at + 301 + QUOTE_TTL_MS)["fresh_quotes"]

    with ExitStack() as books:
        reopened = ForwardStudy(tmp_path, books)
        assert all(arm.paper.position(symbol) for arm in reopened.arms.values())
        assert not report(tmp_path, now_ms())["fresh_quotes"]


def test_study_rejects_changes_to_locked_protocol(tmp_path, monkeypatch):
    with ExitStack() as books:
        ForwardStudy(tmp_path, books)
    monkeypatch.setattr("server.strategy_forward.PROTOCOL", {"version": 999})
    with ExitStack() as books, pytest.raises(ValueError, match="protocol changed"):
        ForwardStudy(tmp_path, books)


def test_checkpoint_is_saved_once_only_when_quotes_and_sample_are_ready(tmp_path, monkeypatch):
    with ExitStack() as books:
        study = ForwardStudy(tmp_path, books)
        state = {"fresh_quotes": False, "checked_at": "first", "arms": {}, "checks": {"enough_trades": True}}
        monkeypatch.setattr("server.strategy_forward.report", lambda *_: state)
        study.checkpoint(now_ms())
        assert not study.book.db.execute("SELECT result FROM study_checkpoint").fetchone()
        state["fresh_quotes"] = True
        study.checkpoint(now_ms())
        first = study.book.db.execute("SELECT result FROM study_checkpoint").fetchone()[0]
        state["checked_at"] = "later"
        study.checkpoint(now_ms())
        assert study.book.db.execute("SELECT result FROM study_checkpoint").fetchone()[0] == first


def test_gap_audit_and_expired_quotes(tmp_path):
    with ExitStack() as books:
        study = ForwardStudy(tmp_path, books)
        at = study.last_seen
        study.publish(at + 60000)
        state = report(tmp_path, at + 60000)
        assert state["last_gap"] == [at, at + 60000]
        assert state["alive"] and not state["fresh_quotes"]
        assert state["arms"]["candidate"]["net_return_pct"] is None
        assert not report(tmp_path, at + 70000)["alive"]


def test_supervisor_restarts_crash_but_stops_on_normal_exit(tmp_path, monkeypatch):
    from server import forward_watch as watch
    calls = []
    monkeypatch.setattr(watch, "run_once", lambda *_: calls.append(1) or len(calls) == 1)
    monkeypatch.setattr(watch.time, "sleep", lambda _: None)
    monkeypatch.setattr(watch, "configure_log", lambda _: None)
    watch.supervise(tmp_path)
    assert len(calls) == 2
    (tmp_path / "paused").touch()
    watch.supervise(tmp_path)
    assert len(calls) == 2


def test_stalled_child_replaced(tmp_path, monkeypatch):
    from server import forward_watch as watch

    class Stalled:
        pid = 1
        running = True

        def start(self):
            pass

        def is_alive(self):
            return self.running

        def join(self, timeout):
            pass

        def terminate(self):
            self.running = False

        def close(self):
            assert not self.running

    child = Stalled()
    monkeypatch.setattr(watch.mp.get_context("spawn"), "Process", lambda **kwargs: child)
    monkeypatch.setattr(watch, "STALL_SECONDS", -1)
    assert watch.run_once(tmp_path, tmp_path / "paused")
    assert not child.running


def test_forward_dashboard_is_read_only_and_fails_closed(tmp_path):
    import asyncio
    import httpx
    from server.main import create_app

    async def check():
        directory = tmp_path / "study"
        app = create_app(tmp_path / "desk.db", live=False, study_dir=directory)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as client:
            url = "/api/strategy-forward"
            assert (await client.get(url)).json() == {"status": "not_started"}
            assert not directory.exists()
            directory.mkdir()
            with ExitStack() as books:
                study = ForwardStudy(directory, books)
                study.publish(now_ms() - 60000)
                data = (await client.get(url)).json()
                assert data["status"] == "ready" and not data["alive"]
                assert data["arms"]["candidate"]["net_return_pct"] is None
                assert (await client.post(url)).status_code in (404, 405)
                study.book.db.execute("DELETE FROM study_progress")
                study.book.db.commit()
                assert (await client.get(url)).status_code == 503

    asyncio.run(check())
