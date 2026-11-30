import asyncio
import json
import logging
import math

import httpx
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from .engine import CLOCK_SKEW_MS, Engine, now_ms
from .models import ASSETS, MINUTE, Bar, Tick

BINANCE = "Binance"
BINANCE_SOCKET = "wss://data-stream.binance.vision/stream"
BINANCE_HISTORY = "https://data-api.binance.vision/api/v3/klines"
BINANCE_SYMBOLS = [symbol for symbol, asset in ASSETS.items() if asset.provider == BINANCE]
log = logging.getLogger(__name__)


def valid_bar(bar: Bar) -> bool:
    prices = (bar.open, bar.high, bar.low, bar.close)
    return (bar.time > 0 and bar.time % MINUTE == 0 and
            all(math.isfinite(p) and p > 0 for p in prices) and
            bar.low <= min(bar.open, bar.close) <= max(bar.open, bar.close) <= bar.high and
            math.isfinite(bar.volume) and bar.volume >= 0)


def accept_tick(engine: Engine, symbol: str, timestamp: int, price: float, at: int):
    if math.isfinite(price) and price > 0:
        engine.on_tick(Tick(symbol, timestamp, price), at)


def accept_bar(engine: Engine, symbol: str, bar: Bar, at: int):
    if valid_bar(bar) and bar.time + MINUTE <= at + CLOCK_SKEW_MS:
        engine.on_bar(symbol, bar, at)


def parse_binance(engine: Engine, message: dict, at: int):
    if not isinstance(message, dict):
        return
    data = message.get("data", {})
    if not isinstance(data, dict):
        return
    symbol = data.get("s")
    if symbol not in BINANCE_SYMBOLS:
        return
    if data.get("e") == "trade":
        accept_tick(engine, symbol, int(data["T"]), float(data["p"]), at)
    elif data.get("e") == "kline" and data["k"]["x"]:
        entry = data["k"]
        accept_bar(engine, symbol, Bar(int(entry["t"]), *(float(entry[key]) for key in ("o", "h", "l", "c", "v"))), at)


async def binance_history(engine: Engine):
    async with httpx.AsyncClient(timeout=10) as client:
        for symbol in BINANCE_SYMBOLS:
            response = await client.get(BINANCE_HISTORY, params={"symbol": symbol, "interval": "1m", "limit": 1000})
            response.raise_for_status()
            at = now_ms()
            bars = [Bar(row[0], *map(float, row[1:6])) for row in response.json() if row[6] < at]
            engine.book.save_bars(symbol, [bar for bar in bars if valid_bar(bar)], historical=True)


def binance_streams() -> str:
    return "/".join(f"{symbol.lower()}@{channel}" for symbol in BINANCE_SYMBOLS for channel in ("trade", "kline_1m"))


async def binance_session(engine: Engine, ready):
    async with connect(f"{BINANCE_SOCKET}?streams={binance_streams()}", open_timeout=10,
                       ping_interval=30, ping_timeout=15, close_timeout=3) as socket:
        ready()
        async for message in socket:
            try:
                parse_binance(engine, json.loads(message), now_ms())
            except (ValueError, TypeError, KeyError):
                log.warning("Ignored malformed Binance event")


class FeedError(Exception):
    def __init__(self, status: str, *, permanent: bool = False):
        super().__init__(status)
        self.permanent = permanent


async def reconnect(engine: Engine, provider: str, session, history):
    delay = 2
    history_task = None
    next_history = 0

    async def warm_up():
        nonlocal next_history
        try:
            await history()
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            log.warning("%s historical warm-up unavailable (HTTP %s)", provider, code)
            if code in {418, 429}:
                retry = exc.response.headers.get("Retry-After", "")
                seconds = int(retry) if retry.isdecimal() else 900
                next_history = max(next_history, now_ms() + seconds * 1000)
        except (httpx.HTTPError, ValueError, TypeError, LookupError, AttributeError) as exc:
            log.warning("%s historical warm-up unavailable (%s)", provider, type(exc).__name__)

    def ready():
        nonlocal delay, history_task, next_history
        delay = 2
        engine.status(provider, "Connected")
        if now_ms() >= next_history and (history_task is None or history_task.done()):
            history_task = asyncio.create_task(warm_up())
            next_history = now_ms() + (300_000 if provider == BINANCE else 900_000)

    try:
        while True:
            try:
                await session(ready)
                engine.status(provider, "Disconnected · reconnecting")
            except FeedError as exc:
                engine.status(provider, str(exc))
                if exc.permanent:
                    return
                delay = max(delay, 60)
            except (OSError, TimeoutError, WebSocketException) as exc:
                engine.status(provider, "Unavailable · reconnecting")
                log.warning("%s connection interrupted (%s)", provider, type(exc).__name__)
                response = getattr(exc, "response", None)
                if response and response.status_code in {403, 429, 451}:
                    engine.status(provider, f"Provider access unavailable ({response.status_code})")
                    if response.status_code in {403, 451}:
                        return
                    retry = response.headers.get("Retry-After", "")
                    delay = max(60, int(retry) if retry.isdigit() else 0)
            await asyncio.sleep(delay)
            delay = min(delay * 2, 300)
    finally:
        if history_task is not None:
            history_task.cancel()
            await asyncio.gather(history_task, return_exceptions=True)
