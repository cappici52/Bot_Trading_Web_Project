import asyncio
from dataclasses import astuple, replace
from math import sin

import httpx
import pandas as pd
import pytest

from server.main import create_app
from server.models import Bar, Settings
from server.walkforward import score, walk_forward

HOUR = 3_600_000


def history(count=420):
    return [Bar(i * 3_600_000, v, v + 1, v - 1, v, 50) for i in range(1, count + 1)
            for v in [100 + i / 8 + sin(i / 8) * 3]]


def test_walkforward_is_deterministic_and_separates_final_holdout():
    rows = history()
    report = walk_forward(rows, Settings(), "USDT", "1h", 25)
    assert report == walk_forward(rows, Settings(), "USDT", "1h", 25)
    assert {row["strategy"] for row in report["results"]} == {"buy_and_hold", "ema", "technical"}
    for strategy in report["results"]:
        assert len(strategy["folds"]) == 3
        assert all(fold["train_end"] < fold["start"] <= fold["end"] < report["holdout_start"] for fold in strategy["folds"])
        assert strategy["final"]["curve"][0]["time"] == report["holdout_start"] + HOUR
        assert strategy["final"]["costs"] >= 0


def test_future_holdout_prices_cannot_change_validation_folds():
    rows = history()
    result = walk_forward(rows, Settings(), "USDT", "1h", 25)
    changed = [replace(bar, open=bar.open * 2, high=bar.high * 2, low=bar.low * 2, close=bar.close * 2)
               if bar.time >= result["holdout_start"] else bar for bar in rows]
    updated = walk_forward(changed, Settings(), "USDT", "1h", 25)
    assert [row["folds"] for row in updated["results"]] == [row["folds"] for row in result["results"]]
    assert updated["data_sha256"] != result["data_sha256"]


def test_signal_waits_for_eligible_open_and_stop_wins_an_ambiguous_bar():
    frame = pd.DataFrame([
        (HOUR, 99, 100, 98, 99),
        (2 * HOUR, 95, 96, 94, 95),
        (3 * HOUR, 100, 120, 80, 110),
        (4 * HOUR, 110, 111, 109, 110),
    ], columns=["time", "open", "high", "low", "close"])
    config = Settings(latency_ms=1, fee_bps=10, slippage_bps=0, spread_bps=0, trailing_stop_pct=0)
    result = score(frame, ["BUY", "HOLD", "HOLD", "HOLD"], 0, 4, config, "USDT", "1h")
    entry, exit = result["fills"]
    assert entry["time"] == 3 * HOUR and entry["price"] == 100
    assert exit["time"] == 3 * HOUR and exit["price"] == 98
    assert result["trades"][0]["exit_reason"] == "Protective stop"
    assert result["expectancy"] == pytest.approx((98 - 100) * entry["quantity"] - entry["fee"] - exit["fee"])
    assert result["costs"] == pytest.approx(entry["fee"] + exit["fee"])


def test_walkforward_rejects_gaps_in_crypto_history():
    rows = history()
    with pytest.raises(ValueError, match="gap"):
        walk_forward(rows[:210] + rows[211:], Settings(), "USDT", "1h", 25)


def test_walkforward_api_saves_configuration_without_importing_csv_into_trading(tmp_path):
    async def run():
        app = create_app(tmp_path / "research.sqlite3", live=False)
        async with app.router.lifespan_context(app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost",
        ) as client:
            assert (await client.post("/api/backtests", json={"symbol": "BTCUSDT"})).status_code == 422
            assert (await client.get("/api/backtests/1")).status_code == 404
            csv = "time,open,high,low,close,volume\n" + "\n".join(
                ",".join(map(str, astuple(bar))) for bar in history()
            )
            response = await client.post("/api/backtests", json={"symbol": "BTCUSDT", "timeframe": "1h", "csv": csv})
            assert response.status_code == 201, response.text
            report = response.json()
            assert len(report["data_sha256"]) == 64
            assert report["configuration"]["input"] == "csv" and "csv" not in report["configuration"]
            assert (await client.get(f"/api/backtests/{report['id']}")).json() == report
            assert (await client.get("/api/bars?symbol=BTCUSDT&timeframe=1h")).json() == []
            assert (await client.get("/api/state")).json()["fills"] == []

    asyncio.run(run())
