from math import sin

from server.decisions import Decisions, swing_frame, swing_signal
from server.models import Bar


def bars(count):
    return [Bar(i * 3_600_000, price, price + 1, price - 1, price, 5)
            for i in range(1, count + 1) for price in [100 + i / 10 + sin(i / 5)]]


def test_swing_uses_only_supplied_completed_candles():
    candles = bars(250)
    first = swing_signal(candles[:230], "trend", "1h")
    second = swing_signal(candles[:230], "trend", "1h")
    assert first == second
    prefix_row = swing_frame(candles[:230]).iloc[-1]
    full_row = swing_frame(candles).iloc[229]
    assert prefix_row.equals(full_row)
    assert {"ema_20", "ema_50", "ema_200", "volume_ratio"} <= set(first[3])
    assert swing_signal(candles, "trend", "1h", "STALE")[0] == "HOLD"
    assert swing_signal(candles[:210] + candles[211:], "trend", "1h")[0] == "HOLD"


def test_decision_identity_is_persistent(tmp_path):
    from server.book import Book

    book = Book(tmp_path / "signals.db")
    decisions = Decisions(book)
    row = {"symbol": "BTCUSDT", "timeframe": "1h", "time": 3600000, "model_version": "swing-technical-1"}
    assert decisions.store("Binance", row, "trend")
    assert not decisions.store("Binance", row, "trend")
    assert decisions.recent() == [row]
    book.db.close()
