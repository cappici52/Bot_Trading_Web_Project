import asyncio
import json
import logging
import math
from collections import deque
from statistics import fmean, pstdev
from heapq import nlargest, nsmallest
from decimal import Decimal, InvalidOperation
from email.utils import parsedate_to_datetime

import httpx
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from ..engine import now_ms
from ..models import Bar
from .types import INTERVALS, LIVE_INTERVALS, QUOTE_TTL_MS, Quote

SOURCE = "Binance"
VENUE = "Binance Spot"
SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT")
WS = "wss://data-stream.binance.vision/stream"
REST = "https://data-api.binance.vision/api/v3"
SESSION_CHECK_MS = 30_000
SNAPSHOT_COOLDOWN_MS = 60_000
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
        self.needs_refresh = False

    def depth(self, quote):
        # Do not count updates beyond the verified snapshot boundaries.
        bids = [p for p in self.bids if p >= self.floor]
        asks = [p for p in self.asks if p <= self.ceiling]
        self.needs_refresh = min(len(bids), len(asks)) < 250 or len(self.bids) + len(self.asks) > 40_000
        if min(len(bids), len(asks)) < 10:
            return None
        buy = sum(p*self.bids[p] for p in nlargest(10, bids))
        sell = sum(p*self.asks[p] for p in nsmallest(10, asks))
        return dict(sequence=quote.sequence, bid_depth=float(buy), ask_depth=float(sell),
                    imbalance=float(100*(buy-sell)/(buy+sell)),
                    spread_bps=float(20_000*(quote.ask-quote.bid)/(quote.ask+quote.bid)))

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
        if bid >= ask:
            raise RecoveryRequired("Crossed order book")
        if bid < self.floor or ask > self.ceiling:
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


def minute_flow(entry):
    try:
        total, buy = Decimal(entry["q"]), Decimal(entry["Q"])
    except (KeyError, InvalidOperation, TypeError, ValueError):
        return None
    if not (total.is_finite() and buy.is_finite() and 0 <= buy <= total and math.isfinite(float(total))):
        return None
    return dict(minute=int(entry["t"]), buy=float(buy), sell=float(total-buy), delta=float(2*buy-total))


def flow_surprise(history, flow):
    if not flow:
        history.clear()
        return None
    if history and flow["minute"] != history[-1][0] + 60_000:
        history.clear()
    values = [amount for _,amount in history]
    size = abs(flow["delta"])
    deviation = pstdev(values) if len(values)==30 else 0
    z = (size - fmean(values))/deviation if deviation else None
    history.append((flow["minute"], size))
    return {**flow, "z":z, "prior":len(values)}


def remember_buy(engine,symbol,time,value):
    if hasattr(engine,"daily_buy"):
        try:
            engine.daily_buy[symbol]=(time,float(value))
        except (TypeError,ValueError,OverflowError):
            engine.daily_buy.pop(symbol,None)


class BinanceSession:
    def __init__(self, engine):
        self.engine = engine
        self.symbols = getattr(engine, "binance_symbols", SYMBOLS)
        self.books = {}
        self.sessions = {}
        self.closed = {}
        self.offset = 0
        self.verified_at = 0
        self.refresh_after = {}
        self.history = {symbol:deque(maxlen=30) for symbol in self.symbols}

    async def refresh_book(self, client, symbol):
        # The socket reader and the verified book stay active during the request.
        candidate = OrderBook(await get(client, "depth", symbol=symbol, limit=1000))
        if candidate.sequence >= self.books[symbol].sequence:
            self.books[symbol] = candidate
        self.refresh_after[symbol] = now_ms() + SNAPSHOT_COOLDOWN_MS

    async def refresh_sessions(self, client):
        info = await get(client, "exchangeInfo", symbols=json.dumps(self.symbols, separators=(",", ":")))
        if {row["symbol"] for row in info["symbols"]} != set(self.symbols):
            raise RecoveryRequired("Exchange metadata is incomplete")
        sessions, rules = {}, {}
        for row in info["symbols"]:
            symbol = row["symbol"]
            sessions[symbol] = ("OPEN" if row["status"] == "TRADING" and row["quoteAsset"] == "USDT" and row.get("isSpotTradingAllowed", True)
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
        for symbol in self.symbols:
            if self.sessions[symbol] != "OPEN":
                continue
            for timeframe, step in LIVE_INTERVALS.items():
                limit = getattr(self.engine, "minute_history_limit", 251) if timeframe == "1m" else 501
                rows = await get(client, "klines", symbol=symbol, interval=timeframe, limit=limit)
                at = now_ms()
                expected = (at + self.offset) // step * step - step
                bars = [candle(row[0], row[1:6], timeframe) for row in rows if int(row[0]) <= expected]
                if not contiguous([bar.time for bar in bars], step, expected):
                    raise RecoveryRequired(f"{symbol} {timeframe} candle gap")
                self.engine.book.save_market_bars(SOURCE, VENUE, "USDT", symbol, timeframe, bars, at)
                if timeframe=="1d":
                    row=next(r for r in reversed(rows) if int(r[0])==expected)
                    remember_buy(self.engine,symbol,expected,row[9] if len(row)>9 else None)
                self.closed[symbol, timeframe] = bars[-1].time
                self.engine.candles_closed[symbol, timeframe] = bars[-1].time
        for symbol in self.symbols:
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
                self.engine.depth[symbol] = self.books[symbol].depth(quote)
                self.engine.on_quote(quote)
                observer = getattr(self.engine, "observe_book", None)
                if observer:
                    observer(self.books[symbol], quote)
        if event["e"] == "kline" and event["k"]["x"] is True:
            entry = event["k"]
            timeframe = entry["i"]
            bar = candle(entry["t"], (entry[k] for k in ("o", "h", "l", "c", "v")), timeframe)
            if bar.time <= self.closed[symbol, timeframe]:
                return
            if bar.time != self.closed[symbol, timeframe] + LIVE_INTERVALS[timeframe]:
                raise RecoveryRequired("Missing closed candle")
            self.engine.book.save_market_bars(SOURCE, VENUE, "USDT", symbol, timeframe, [bar], received_at)
            self.closed[symbol, timeframe] = bar.time
            self.engine.candles_closed[symbol, timeframe] = bar.time
            self.engine.live_candles[symbol, timeframe] = bar.time
            if timeframe=="1d":
                remember_buy(self.engine,symbol,bar.time,entry.get("V"))
            if timeframe == "1h" and not self.engine.halted:
                self.engine.league_hours[symbol] = bar.time
            if timeframe == "1m":
                self.engine.minute_flow[symbol] = flow_surprise(self.history[symbol], minute_flow(entry))

    async def run(self):
        # Buffer events received while the REST snapshots are being reconciled.
        streams = "/".join(f"{symbol.lower()}@{channel}" for symbol in self.symbols
                           for channel in ("depth", *(f"kline_{interval}" for interval in LIVE_INTERVALS)))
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
            refresh = None
            try:
                done, _ = await asyncio.wait((reader, recovery), return_when=asyncio.FIRST_COMPLETED)
                if reader in done:
                    await reader
                    raise RecoveryRequired("WebSocket closed during recovery")
                await recovery
                self.engine.status(SOURCE, "Connected")
                # Rotate shortly before the venue's 24-hour connection limit.
                async with asyncio.timeout(23*3600 + 55*60):
                    while not reader.done():
                        if refresh is not None and refresh.done():
                            await refresh
                            refresh = None
                        if refresh is None:
                            for symbol, book in self.books.items():
                                if book.needs_refresh and now_ms() >= self.refresh_after.get(symbol, 0):
                                    refresh = asyncio.create_task(self.refresh_book(client, symbol))
                                    break
                        if now_ms() - self.verified_at >= SESSION_CHECK_MS:
                            await self.refresh_sessions(client)
                        payload, at = await asyncio.wait_for(buffer.get(), timeout=8)
                        # The snapshot discards old depth sequences. Do not process any
                        # eligible event whose receive time is already stale.
                        if now_ms() - at <= QUOTE_TTL_MS:
                            self.process(payload, at)
                await reader
            finally:
                tasks = [reader, recovery] + ([refresh] if refresh else [])
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)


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
