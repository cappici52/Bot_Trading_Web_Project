import asyncio
import json
import logging
import math
from decimal import Decimal, InvalidOperation
from email.utils import parsedate_to_datetime

import httpx
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from ..engine import now_ms
from ..models import Bar
from .types import INTERVALS, QUOTE_TTL_MS, Quote

SOURCE = "Binance"
VENUE = "Binance Spot"
SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT")
WS = "wss://data-stream.binance.vision/stream"
REST = "https://data-api.binance.vision/api/v3"
SESSION_CHECK_MS = 30_000
log = logging.getLogger(__name__)


class RecoveryRequired(Exception):
    pass


class OrderBook:
    def __init__(self, snapshot: dict):
        self.sequence = int(snapshot["lastUpdateId"])
        self.bids = {}
        self.asks = {}
        self.update(self.bids, snapshot["bids"])
        self.update(self.asks, snapshot["asks"])
        if not self.bids or not self.asks:
            raise RecoveryRequired("Empty depth snapshot")
        self.floor = min(self.bids)
        self.ceiling = max(self.asks)

    @staticmethod
    def update(levels, changes):
        for price, quantity in changes:
            price, quantity = Decimal(price), Decimal(quantity)
            if not price.is_finite() or not quantity.is_finite() or price <= 0 or quantity < 0:
                raise RecoveryRequired("Invalid depth level")
            if quantity:
                levels[price] = quantity
            else:
                levels.pop(price, None)

    def apply(self, event: dict, received_at: int, venue_at: int) -> Quote | None:
        first, final = int(event["U"]), int(event["u"])
        if first > final or first > self.sequence + 1:
            raise RecoveryRequired("Depth sequence gap")
        if final <= self.sequence:
            return None
        self.update(self.bids, event["b"])
        self.update(self.asks, event["a"])
        self.sequence = final
        if not self.bids or not self.asks or len(self.bids) + len(self.asks) > 80_000:
            raise RecoveryRequired("Depth snapshot must be refreshed")
        bid, ask = max(self.bids), min(self.asks)
        if bid < self.floor or ask > self.ceiling or bid >= ask:
            raise RecoveryRequired("Unverified top of book")
        timestamp = int(event["E"])
        if not -1_000 <= venue_at - timestamp <= QUOTE_TTL_MS:
            raise RecoveryRequired("Depth event timestamp is stale or outside the clock tolerance")
        return Quote(event["s"], SOURCE, VENUE, "USDT", timestamp, received_at,
                     final, bid, self.bids[bid], ask, self.asks[ask], venue_at - received_at)


async def get(client, path, **params):
    response = await client.get(f"{REST}/{path}", params=params)
    response.raise_for_status()
    return response.json()


def candle(start, values, timeframe):
    bar = Bar(int(start), *map(float, values))
    if (bar.time <= 0 or bar.time % INTERVALS[timeframe] or
            not all(math.isfinite(v) for v in (bar.open, bar.high, bar.low, bar.close, bar.volume)) or
            not 0 < bar.low <= min(bar.open, bar.close) <= max(bar.open, bar.close) <= bar.high or bar.volume < 0):
        raise RecoveryRequired("Invalid OHLCV")
    return bar


def contiguous(times: list[int], step: int, expected: int) -> bool:
    return bool(times) and times[-1] == expected and all(b - a == step for a, b in zip(times, times[1:]))


class BinanceSession:
    def __init__(self, engine):
        self.engine = engine
        self.books = {}
        self.sessions = {}
        self.closed = {}
        self.offset = 0
        self.verified_at = 0

    async def refresh_sessions(self, client):
        info = await get(client, "exchangeInfo", symbols=json.dumps(SYMBOLS, separators=(",", ":")))
        if {row["symbol"] for row in info["symbols"]} != set(SYMBOLS):
            raise RecoveryRequired("Exchange metadata is incomplete")
        sessions, rules = {}, {}
        for row in info["symbols"]:
            symbol = row["symbol"]
            sessions[symbol] = ("OPEN" if row["status"] == "TRADING" and row["quoteAsset"] == "USDT"
                                else "HALTED" if row["status"] == "HALT" else "CLOSED")
            rules[symbol] = {item["filterType"]: item for item in row["filters"]}
        if self.sessions and self.sessions != sessions:
            raise RecoveryRequired("Instrument session changed")
        self.sessions = sessions
        self.engine.sessions.update(sessions)
        self.engine.instrument_rules.update(rules)
        self.verified_at = now_ms()

    def session_guard(self, symbol, at):
        return self.sessions.get(symbol, "UNKNOWN") if 0 <= at - self.verified_at <= SESSION_CHECK_MS + 10_000 else "UNKNOWN"

    async def recover(self, client):
        start = now_ms()
        clock = await get(client, "time")
        end = now_ms()
        if end - start > 3_000:
            raise RecoveryRequired("Cannot validate venue clock")
        self.offset = int(clock["serverTime"]) - (start + end) // 2
        await self.refresh_sessions(client)
        # Recover candles before the depth snapshot so the sequence buffer stays short.
        for symbol in SYMBOLS:
            if self.sessions[symbol] != "OPEN":
                continue
            for timeframe, step in INTERVALS.items():
                rows = await get(client, "klines", symbol=symbol, interval=timeframe, limit=251 if timeframe == "1m" else 501)
                at = now_ms()
                expected = (at + self.offset) // step * step - step
                bars = [candle(row[0], row[1:6], timeframe) for row in rows if int(row[0]) <= expected]
                if not contiguous([bar.time for bar in bars], step, expected):
                    raise RecoveryRequired(f"{symbol} {timeframe} candle gap")
                self.engine.book.save_market_bars(SOURCE, VENUE, "USDT", symbol, timeframe, bars, at)
                self.closed[symbol, timeframe] = bars[-1].time
                self.engine.candles_closed[symbol, timeframe] = bars[-1].time
        for symbol in SYMBOLS:
            if self.sessions[symbol] == "OPEN":
                self.books[symbol] = OrderBook(await get(client, "depth", symbol=symbol, limit=1000))

    def process(self, payload, received_at):
        event = payload.get("data", {})
        symbol = event.get("s")
        if self.sessions.get(symbol) != "OPEN":
            return
        if event["e"] == "depthUpdate":
            quote = self.books[symbol].apply(event, received_at, received_at + self.offset)
            if quote:
                self.engine.on_quote(quote)
        if event["e"] == "kline" and event["k"]["x"] is True:
            entry = event["k"]
            timeframe = entry["i"]
            bar = candle(entry["t"], (entry[k] for k in ("o", "h", "l", "c", "v")), timeframe)
            if bar.time <= self.closed[symbol, timeframe]:
                return
            if bar.time != self.closed[symbol, timeframe] + INTERVALS[timeframe]:
                raise RecoveryRequired("Missing closed candle")
            self.engine.book.save_market_bars(SOURCE, VENUE, "USDT", symbol, timeframe, [bar], received_at)
            self.closed[symbol, timeframe] = bar.time
            self.engine.candles_closed[symbol, timeframe] = bar.time
            self.engine.live_candles[symbol, timeframe] = bar.time

    async def run(self):
        # Buffer events received while the REST snapshots are being reconciled.
        streams = "/".join(f"{symbol.lower()}@{channel}" for symbol in SYMBOLS
                           for channel in ("depth", *(f"kline_{interval}" for interval in INTERVALS)))
        async with httpx.AsyncClient(timeout=8) as client, connect(
            f"{WS}?streams={streams}", open_timeout=10, ping_interval=30, ping_timeout=10,
            close_timeout=3, max_queue=32,
        ) as socket:
            recovery = asyncio.create_task(self.recover(client))
            buffer = asyncio.Queue(maxsize=600)

            async def read():
                async for message in socket:
                    try:
                        buffer.put_nowait((json.loads(message), now_ms()))
                    except asyncio.QueueFull as exc:
                        raise RecoveryRequired("Recovery buffer full") from exc

            reader = asyncio.create_task(read())
            try:
                done, _ = await asyncio.wait((reader, recovery), return_when=asyncio.FIRST_COMPLETED)
                if reader in done:
                    await reader
                    raise RecoveryRequired("WebSocket closed during recovery")
                await recovery
                self.engine.status(SOURCE, "Connected")
                async with asyncio.timeout(3500):
                    while not reader.done():
                        if now_ms() - self.verified_at >= SESSION_CHECK_MS:
                            await self.refresh_sessions(client)
                        payload, at = await asyncio.wait_for(buffer.get(), timeout=8)
                        # The snapshot discards old depth sequences. Do not process any
                        # eligible event whose receive time is already stale.
                        if now_ms() - at <= QUOTE_TTL_MS:
                            self.process(payload, at)
                await reader
            finally:
                for task in (reader, recovery):
                    task.cancel()
                await asyncio.gather(reader, recovery, return_exceptions=True)


def retry_delay(value: str) -> float:
    if value.isdecimal():
        return int(value)
    try:
        return max(0, parsedate_to_datetime(value).timestamp() - now_ms() / 1000)
    except (TypeError, ValueError, OverflowError):
        return 900


async def run_binance(engine):
    delay = 2
    while True:
        start = now_ms()
        engine.status(SOURCE, "Recovering")
        session = BinanceSession(engine)
        engine.session_guards[SOURCE] = session.session_guard
        try:
            await session.run()
        except (WebSocketException, httpx.HTTPError, RecoveryRequired, OSError, TimeoutError,
                ValueError, KeyError, TypeError, InvalidOperation, AttributeError) as exc:
            response = getattr(exc, "response", None)
            code = getattr(response, "status_code", None)
            # Only our validation messages are safe to persist. Never store HTTP payloads.
            detail = str(exc) if isinstance(exc, RecoveryRequired) else type(exc).__name__
            engine.binance_failure = (now_ms(), f"HTTP {code}" if code else detail)
            log.warning("Binance public feed disconnected (%s, HTTP %s)", detail, code)
            if code in {401, 403, 451}:
                engine.status(SOURCE, "Provider access unavailable")
                return
            if code in {418, 429}:
                delay = max(delay, retry_delay(response.headers.get("Retry-After", "")))
        engine.status(SOURCE, "Disconnected · reconnecting")
        if now_ms() - start > 120_000:
            delay = 2 if delay <= 300 else delay
        await asyncio.sleep(delay)
        delay = min(delay * 2, 300)
