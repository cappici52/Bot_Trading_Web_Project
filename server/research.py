import csv
from dataclasses import dataclass
from io import StringIO
from math import sqrt

import numpy as np

from .models import MINUTE, WARMUP, Bar, Settings
from .feeds import valid_bar
from .market_data.types import INTERVALS
from .strategies import STRATEGIES, decision, indicators


@dataclass
class Holding:
    quantity: float
    entry: float
    peak: float


def parse_csv(source: str, at: int, timeframe: str = "1m") -> list[Bar]:
    step = INTERVALS[timeframe]
    reader = csv.DictReader(StringIO(source.lstrip("\ufeff")))
    if reader.fieldnames != ["time", "open", "high", "low", "close", "volume"]:
        raise ValueError("CSV header must be time,open,high,low,close,volume.")
    bars = []
    for line, row in enumerate(reader, 2):
        if line > 20_001:
            raise ValueError("CSV is limited to 20,000 candles.")
        try:
            bar = Bar(int(row["time"]), *(float(row[key]) for key in reader.fieldnames[1:]))
            if (None in row or not valid_bar(bar) or bar.time % step or bar.time + step > at
                    or (bars and bar.time <= bars[-1].time)):
                raise ValueError
        except (ValueError, TypeError) as exc:
            if timeframe == "1m":
                raise ValueError(f"Invalid candle at CSV line {line}. Use ascending UTC epoch milliseconds.") from exc
            raise ValueError(f"Invalid swing candle at CSV line {line}.") from exc
        bars.append(bar)
    return bars


def simulate(frame, start: int, stop: int, strategy: str, config: Settings, currency: str) -> dict:
    capital = config.capital(currency)
    cash, equity_high, drawdown = capital, capital, 0.0
    equity = [capital]
    holding = None
    pending = None
    risk_halted = False
    trades = 0
    costs = 0.0
    for row in frame.iloc[start:stop].itertuples(index=False):
        opening, close = float(row.open), float(row.close)
        if pending and row.time > pending[1] + MINUTE:
            pending = None  # A disconnected session cannot complete a stale signal.
        if pending and row.time >= pending[1]:
            side, _ = pending
            price = config.fill_price(opening, side)
            if side == "BUY" and not holding and not risk_halted:
                budget = cash * min(config.allocation_pct / 100, config.max_exposure_pct / 100,
                                    1 / (1 + config.fee_bps / 10_000))
                fee = config.fee(budget)
                holding = Holding(budget / price, price, opening)
                cash -= budget + fee
                costs += fee + abs(opening - price) * holding.quantity
                trades += 1
            elif side == "SELL" and holding:
                proceeds = price * holding.quantity
                fee = config.fee(proceeds)
                cash += proceeds - fee
                costs += fee + abs(opening - price) * holding.quantity
                holding = None
                trades += 1
            pending = None
        mark = holding.quantity * close if holding else 0.0
        current = cash + mark
        equity.append(current)
        equity_high = max(equity_high, current)
        drawdown = max(drawdown, 1 - current / equity_high)
        if drawdown >= config.max_drawdown_pct / 100:
            risk_halted = True
        if not pending:
            action, _ = decision(row, strategy)
            # The bar open at the decision timestamp is tradable only with zero latency.
            due = int(row.time) + MINUTE + (MINUTE if config.latency_ms else 0)
            if holding:
                holding.peak = max(holding.peak, close)
                if action == "SELL" or config.exit_reason(close, holding.entry, holding.peak):
                    pending = ("SELL", due)
            elif action == "BUY" and not risk_halted:
                pending = ("BUY", due)

    returns = np.diff(equity) / np.asarray(equity[:-1])
    deviation = float(np.std(returns, ddof=1)) if returns.size > 1 else 0
    return {
        "net_return_pct": 100 * (equity[-1] / capital - 1),
        "max_drawdown_pct": 100 * drawdown,
        "sharpe_per_bar": float(np.mean(returns) / deviation) if deviation > 0 else None,
        "costs": costs,
        "fills": trades,
        "ending_equity": equity[-1],
        "open_position": holding is not None,
    }


def compare(bars: list[Bar], config: Settings, currency: str, test_pct: int) -> dict:
    if len(bars) < 160:
        raise ValueError("At least 160 closed one-minute bars are required.")
    split = int(len(bars) * (100 - test_pct) / 100)
    if split <= WARMUP:
        raise ValueError("Add more historical bars or reduce the out-of-sample share.")
    frame = indicators(bars)
    results = []
    for strategy in STRATEGIES:
        earlier = simulate(frame, WARMUP, split, strategy, config, currency)
        test = simulate(frame, split, len(frame), strategy, config, currency)
        sharpe = test["sharpe_per_bar"]
        score = (sharpe or 0) * 100 + test["net_return_pct"] - test["max_drawdown_pct"]
        results.append(dict(strategy=strategy, earlier=earlier, out_of_sample=test, score=score))
    results.sort(key=lambda row: row["score"], reverse=True)
    return dict(results=results, total_bars=len(bars), test_bars=len(bars) - split,
                test_start=bars[split].time, end=bars[-1].time, currency=currency)
