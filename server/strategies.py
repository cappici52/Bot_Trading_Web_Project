from dataclasses import asdict

import numpy as np
import pandas as pd

from .models import Bar, WARMUP

STRATEGIES = ("trend", "reversion", "momentum", "regime")


def smoothed(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def indicators(bars: list[Bar]) -> pd.DataFrame:
    frame = pd.DataFrame([asdict(bar) for bar in bars])
    close, high, low = frame.close, frame.high, frame.low
    frame["ema_fast"] = close.ewm(span=12, adjust=False, min_periods=12).mean()
    frame["ema_slow"] = close.ewm(span=26, adjust=False, min_periods=26).mean()
    frame["macd"] = frame.ema_fast - frame.ema_slow
    frame["macd_signal"] = frame.macd.ewm(span=9, adjust=False, min_periods=9).mean()
    delta = close.diff()
    gain = smoothed(delta.clip(lower=0), 14)
    loss = smoothed(-delta.clip(upper=0), 14)
    frame["rsi"] = (100 * gain / (gain + loss)).mask((gain + loss) == 0, 50)
    frame["bb_mid"] = close.rolling(20).mean()
    width = 2 * close.rolling(20).std(ddof=0)
    frame["bb_high"] = frame.bb_mid + width
    frame["bb_low"] = frame.bb_mid - width
    true_range = pd.concat([high - low, (high - close.shift()).abs(),
                            (low - close.shift()).abs()], axis=1).max(axis=1)
    frame["atr"] = smoothed(true_range, 14)
    up, down = high.diff(), -low.diff()
    plus = smoothed(up.where((up > down) & (up > 0), 0), 14)
    minus = smoothed(down.where((down > up) & (down > 0), 0), 14)
    directional = (100 * (plus - minus).abs() / (plus + minus)).mask((plus + minus) == 0, 0)
    frame["adx"] = smoothed(directional, 14)
    frame["momentum"] = close.pct_change(10)
    return frame


def decision(row, strategy: str) -> tuple[str, str]:
    if not all(np.isfinite(value) for value in (row.rsi, row.adx, row.atr, row.macd_signal, row.bb_mid, row.momentum)):
        return "HOLD", "Warm-up"
    regime = "Trending" if row.adx >= 25 else "Ranging"
    if row.atr / row.close > 0.04:
        return "HOLD", "High volatility"
    if strategy == "regime":
        strategy = "trend" if regime == "Trending" else "reversion"
    if strategy == "trend":
        buy = row.ema_fast > row.ema_slow and row.macd > row.macd_signal
        sell = row.ema_fast < row.ema_slow
    elif strategy == "reversion":
        buy = row.close < row.bb_low and row.rsi < 35
        sell = row.close >= row.bb_mid or row.rsi > 65
    else:
        buy = row.momentum > 0.002 and 52 < row.rsi < 75
        sell = row.momentum < 0 or row.rsi > 80
    return ("BUY" if buy else "SELL" if sell else "HOLD"), regime


def latest(bars: list[Bar], strategy: str) -> dict:
    if len(bars) < WARMUP:
        return {"action": "HOLD", "regime": "Warm-up", "bars": len(bars), "indicators": {}}
    row = indicators(bars).iloc[-1]
    action, regime = decision(row, strategy)
    values = {name: float(row[name]) for name in (
        "ema_fast", "ema_slow", "rsi", "macd", "macd_signal", "bb_mid",
        "bb_high", "bb_low", "atr", "adx", "momentum",
    ) if np.isfinite(row[name])}
    return {"action": action, "regime": regime, "bars": len(bars), "indicators": values}
