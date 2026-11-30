from math import sin

import pytest

from server.models import MINUTE, Bar, Settings
from server.research import compare, parse_csv, simulate
from server.strategies import indicators

AT = 1_800_000_000_000


def sample(size):
    return [Bar(AT + i * MINUTE, price, price + 1, price - 1, price, 20)
            for i in range(size) for price in [100 + i / 15 + sin(i / 5)]]


def test_compare_has_sorted_finite_holdout_results():
    report = compare(sample(240), Settings(), "USDT", 30)
    assert report["test_bars"] == 72
    assert report["test_start"] == AT + 168 * MINUTE
    scores = [row["score"] for row in report["results"]]
    assert scores == sorted(scores, reverse=True)
    assert len(scores) == 4
    assert any(row["out_of_sample"]["costs"] > 0 for row in report["results"])


def test_fill_cannot_use_signal_candle_or_trade_before_latency(monkeypatch):
    frame = indicators(sample(150))
    start = 90
    monkeypatch.setattr("server.research.decision", lambda row, strategy: ("BUY", "Trending"))
    config = Settings(latency_ms=250)
    assert simulate(frame, start, start + 1, "trend", config, "USD")["fills"] == 0
    assert simulate(frame, start, start + 2, "trend", config, "USD")["fills"] == 0
    assert simulate(frame, start, start + 3, "trend", config, "USD")["fills"] == 1
    config = Settings(latency_ms=0)
    assert simulate(frame, start, start + 2, "trend", config, "USD")["fills"] == 1


def test_csv_validates_times_and_ohlc():
    header = "time,open,high,low,close,volume\n"
    row = f"{AT - MINUTE},120,130,110,128,15\n"
    assert parse_csv(header + row, AT)[0].close == 128
    for invalid in (f"{AT},120,130,110,128,15", row.replace("130", "100"), row + row):
        with pytest.raises(ValueError, match="Invalid candle"):
            parse_csv(header + invalid, AT)
