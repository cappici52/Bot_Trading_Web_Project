import json

import numpy as np

from .market_data.types import INTERVALS
from .strategies import decision, indicators

SWING_TIMEFRAMES = ("1h", "4h", "1d")
VERSION = "swing-technical-1"
WARMUP = 200


def swing_frame(bars):
    frame = indicators(bars)
    for span in (20, 50, 200):
        frame[f"ema_{span}"] = frame.close.ewm(span=span, adjust=False, min_periods=span).mean()
    frame["volume_average"] = frame.volume.rolling(20).mean()
    frame["volume_ratio"] = frame.volume / frame.volume_average.replace(0, np.nan)
    frame["macd_histogram"] = frame.macd - frame.macd_signal
    return frame


def decide(row, strategy):
    action, regime = decision(row, strategy)
    if action == "BUY" and strategy in {"trend", "regime"} and regime == "Trending":
        if not row.close > row.ema_50 > row.ema_200:
            return "HOLD", regime, ["Long-term trend filter did not pass"]
    reason = "Entry rules passed" if action == "BUY" else "Exit rules passed" if action == "SELL" else "No actionable signal"
    return action, regime, [reason]


def swing_signal(bars, strategy, timeframe, quality="OK"):
    if quality != "OK":
        return "HOLD", "Waiting", ["Live data quality check failed"], {}
    step = INTERVALS[timeframe]
    if len(bars) < WARMUP or any(b.time - a.time != step for a, b in zip(bars, bars[1:])):
        return "HOLD", "Warm-up", ["Incomplete candle history"], {}
    row = swing_frame(bars).iloc[-1]
    action, regime, reasons = decide(row, strategy)
    fields = ("ema_20", "ema_50", "ema_200", "rsi", "adx", "macd", "macd_histogram", "atr", "volume_ratio")
    return action, regime, reasons, {key: float(row[key]) for key in fields if np.isfinite(row[key])}


class Decisions:
    def __init__(self, book):
        self.db = book.db
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS paper_signals("
            "source TEXT NOT NULL,symbol TEXT NOT NULL,timeframe TEXT NOT NULL,candle_time INTEGER NOT NULL,"
            "strategy TEXT NOT NULL,model_version TEXT NOT NULL,payload TEXT NOT NULL,"
            "PRIMARY KEY(source,symbol,timeframe,candle_time,strategy,model_version))"
        )

    def store(self, source, signal, strategy):
        with self.db:
            inserted = self.db.execute("INSERT OR IGNORE INTO paper_signals VALUES (?,?,?,?,?,?,?)",
                                       (source, signal["symbol"], signal["timeframe"], signal["time"],
                                        strategy, signal["model_version"], json.dumps(signal, allow_nan=False)))
        return inserted.rowcount == 1

    def recent(self, limit=100):
        return [json.loads(row["payload"]) for row in self.db.execute(
            "SELECT payload FROM paper_signals ORDER BY candle_time DESC,rowid DESC LIMIT ?", (limit,)
        )]
