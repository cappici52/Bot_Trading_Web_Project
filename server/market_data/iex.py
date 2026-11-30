import asyncio
import json
import logging
import math
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation

import httpx
import pandas as pd
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from ..engine import now_ms
from ..feeds import FeedError
from ..models import ASSETS, Bar
from .binance import retry_delay
from .iex_calendar import equities_window
from .types import INTERVALS, QUOTE_TTL_MS, Quote

ALPACA = "Alpaca IEX"
VENUE = "IEX"
SOCKET = "wss://stream.data.alpaca.markets/v2/iex"
HISTORY = "https://data.alpaca.markets/v2/stocks/bars"
SYMBOLS = [symbol for symbol, asset in ASSETS.items() if asset.provider == ALPACA]
CHANNELS = ("quotes", "bars", "statuses")
HISTORY_WINDOWS = {"1m": ("1Min", 7), "1h": ("1Hour", 75), "4h": ("4Hour", 220), "1d": ("1Day", 730)}
SIMULATED_RULES = {"LOT_SIZE": {"minQty": "1", "maxQty": "100000", "stepSize": "1"},
                   "PRICE_FILTER": {"tickSize": "0.01"}}
log = logging.getLogger(__name__)


def oauth_token(env):
    token = env.get("ALPACA_DATA_OAUTH_TOKEN", "").strip()
    verified = env.get("ALPACA_DATA_OAUTH_SCOPE", "").strip() == "data"
    return token if token and verified else None


def event_ns(value):
    parsed = pd.Timestamp(value)
    if parsed.tzinfo is None:
        raise ValueError("IEX event has no timezone")
    return parsed.value


def events(raw):
    values = json.loads(raw)
    if not isinstance(values, list) or any(not isinstance(value, dict) for value in values):
        raise ValueError("Malformed IEX event")
    for value in values:
        if value.get("T") == "error":
            code = int(value.get("code", 0))
            raise FeedError(f"IEX access unavailable (code {code})", permanent=code in {401, 402, 403, 405, 409, 410})
    return values


def candle(event):
    bar = Bar(event_ns(event["t"]) // 1_000_000, *(float(event[key]) for key in ("o", "h", "l", "c", "v")))
    if (not all(math.isfinite(value) for value in (bar.open, bar.high, bar.low, bar.close, bar.volume))
            or not 0 < bar.low <= min(bar.open, bar.close) <= max(bar.open, bar.close) <= bar.high or bar.volume < 0):
        raise ValueError("Invalid IEX candle")
    return bar


class IEXState:
    def __init__(self, engine):
        self.engine = engine
        self.halts = {}
        self.last_status = {}
        self.latest_quote = {}
        self.recovered = set()

    def process(self, event, at):
        symbol = event.get("S")
        if symbol not in SYMBOLS:
            return
        kind = event.get("T")
        if kind not in {"s", "q", "b"}:
            return
        ns = event_ns(event["t"])
        ts = ns // 1_000_000
        if kind == "s":
            code, tape = event.get("sc"), event.get("z")
            if ns <= self.last_status.get(symbol, 0):
                return
            self.last_status[symbol] = ns
            if (tape in {"A", "B"} and code == "2") or (tape == "C" and code in {"H", "P", "Q"}):
                self.halts[symbol] = ns
                self.engine.sessions[symbol] = "HALTED"
                self.engine.quotes.pop(symbol, None)
            if (tape in {"A", "B"} and code == "3") or (tape == "C" and code == "T"):
                self.halts.pop(symbol, None)
                self.engine.sessions[symbol] = "UNKNOWN"
                self.engine.quotes.pop(symbol, None)
            return
        if kind == "b":
            if ts % INTERVALS["1m"] == 0 and ts + INTERVALS["1m"] <= at and equities_window(ts)[0] == "OPEN":
                self.engine.book.save_market_bars(ALPACA, VENUE, "USD", symbol, "1m", [candle(event)], at)
                key = symbol, "1m"
                self.engine.candles_closed[key] = max(ts, self.engine.candles_closed.get(key, 0))
            return
        if (symbol not in self.recovered or symbol in self.halts or ns <= self.latest_quote.get(symbol, 0)
                or ns <= self.last_status.get(symbol, 0) or not -1_000 <= at - ts <= QUOTE_TTL_MS
                or equities_window(ts)[0] != "OPEN" or equities_window(at)[0] != "OPEN"):
            return
        self.latest_quote[symbol] = ns
        bid, ask, bid_size, ask_size = (Decimal(str(event[key])) for key in ("bp", "ap", "bs", "as"))
        conditions = event.get("c", [])
        if (not conditions or set(conditions) != {"R"} or event.get("bx") != "V" or event.get("ax") != "V"
                or not all(value.is_finite() and value > 0 for value in (bid, ask, bid_size, ask_size)) or bid >= ask):
            self.engine.quotes.pop(symbol, None)
            self.engine.sessions[symbol] = "UNKNOWN"
            return
        self.engine.sessions[symbol] = "OPEN"
        # Use the reported number as a conservative share bound even on messages
        # where the source's older schema treats the number as a lot count.
        self.engine.on_quote(Quote(symbol, ALPACA, VENUE, "USD", ts, at, ns, bid, bid_size, ask, ask_size), at)

    async def recover(self, token):
        observed = set()
        now = datetime.now(UTC)
        end = now - timedelta(minutes=20)
        async with httpx.AsyncClient(timeout=10, headers={"Authorization": f"Bearer {token}"}) as client:
            for interval, (timeframe, days) in HISTORY_WINDOWS.items():
                params = {"symbols": ",".join(SYMBOLS), "timeframe": timeframe, "feed": "iex", "adjustment": "raw",
                          "start": (now - timedelta(days=days)).isoformat(), "end": end.isoformat(), "limit": 4000}
                for _ in range(3):
                    response = await client.get(HISTORY, params=params)
                    response.raise_for_status()
                    page = response.json()
                    at = now_ms()
                    for symbol, rows in (page.get("bars") or {}).items():
                        if symbol not in SYMBOLS:
                            continue
                        bars = [candle(row) for row in rows]
                        bars = [bar for bar in bars if bar.time + INTERVALS[interval] <= at and
                                (interval != "1m" or equities_window(bar.time)[0] == "OPEN")]
                        if bars:
                            self.engine.book.save_market_bars(ALPACA, VENUE, "USD", symbol, interval, bars, at)
                            if interval == "1m":
                                observed.add(symbol)
                                key = symbol, interval
                                self.engine.candles_closed[key] = max(bars[-1].time, self.engine.candles_closed.get(key, 0))
                    next_page = page.get("next_page_token")
                    if not next_page:
                        break
                    params["page_token"] = next_page
                    await asyncio.sleep(0.5)
        self.recovered = observed


async def run_iex(engine, token):
    delay = 5
    state = IEXState(engine)
    while True:
        engine.status(ALPACA, "Recovering")
        state.recovered.clear()
        started = now_ms()
        try:
            async with connect(SOCKET, open_timeout=10, close_timeout=3, max_queue=256) as socket:
                async with asyncio.timeout(10):
                    events(await socket.recv())
                    await socket.send(json.dumps({"action": "auth", "key": "oauth", "secret": token}))
                    if not any(event.get("msg") == "authenticated" for event in events(await socket.recv())):
                        raise FeedError("IEX authentication unavailable", permanent=True)
                    await socket.send(json.dumps({"action": "subscribe", **{channel: SYMBOLS for channel in CHANNELS}}))
                    receipt = events(await socket.recv())
                    sub = next((event for event in receipt if event.get("T") == "subscription"), {})
                    if any(not set(SYMBOLS).issubset(sub.get(channel, [])) for channel in CHANNELS):
                        raise FeedError("IEX subscription unavailable", permanent=True)
                await state.recover(token)
                engine.entitlements[ALPACA] = "IEX_BASIC"
                for symbol in state.recovered:
                    engine.instrument_rules[symbol] = SIMULATED_RULES
                    if symbol in state.halts:
                        engine.sessions[symbol] = "HALTED"
                engine.status(ALPACA, "Connected")
                async for raw in socket:
                    for event in events(raw):
                        try:
                            state.process(event, now_ms())
                        except (ValueError, TypeError, KeyError, OverflowError, InvalidOperation):
                            symbol = event.get("S")
                            if symbol in SYMBOLS:
                                engine.quotes.pop(symbol, None)
                            log.warning("Ignored malformed IEX market event")
        except FeedError as exc:
            if exc.permanent:
                engine.entitlements.pop(ALPACA, None)
                engine.status(ALPACA, str(exc))
                return
            delay = max(delay, 60)
        except (httpx.HTTPError, WebSocketException, OSError, TimeoutError, ValueError) as exc:
            response = getattr(exc, "response", None)
            code = getattr(response, "status_code", None)
            if code in {401, 403, 451}:
                engine.entitlements.pop(ALPACA, None)
                engine.status(ALPACA, "IEX authentication unavailable")
                return
            if code in {418, 429}:
                delay = max(delay, retry_delay(response.headers.get("Retry-After", "")))
            log.warning("IEX data disconnected (%s, HTTP %s)", type(exc).__name__, code)
        engine.status(ALPACA, "Disconnected · reconnecting")
        await asyncio.sleep(5 if now_ms() - started > 120_000 and delay <= 300 else delay)
        delay = min(delay * 2, 300)
