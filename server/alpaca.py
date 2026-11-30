import asyncio
import json
import logging
from datetime import UTC, datetime, timedelta

import httpx
from websockets.asyncio.client import connect

from .engine import Engine, now_ms
from .feeds import FeedError, accept_bar, accept_tick, valid_bar
from .models import ASSETS, Bar

ALPACA = "Alpaca IEX"
ALPACA_SOCKET = "wss://stream.data.alpaca.markets/v2/iex"
ALPACA_HISTORY = "https://data.alpaca.markets/v2/stocks/bars"
SYMBOLS = [symbol for symbol, asset in ASSETS.items() if asset.provider == ALPACA]
log = logging.getLogger(__name__)


def iso_ms(value: str) -> int:
    return int(datetime.fromisoformat(value).timestamp() * 1000)


def bar_from_event(data: dict) -> Bar:
    return Bar(iso_ms(data["t"]), *(float(data[key]) for key in ("o", "h", "l", "c", "v")))


async def alpaca_history(engine: Engine, key: str, secret: str):
    now = datetime.now(UTC)
    # Historical data has its own path and cannot supply an execution price.
    params = {"symbols": ",".join(SYMBOLS), "timeframe": "1Min", "feed": "iex",
              "start": (now - timedelta(days=7)).isoformat(),
              "end": (now - timedelta(minutes=20)).isoformat(), "limit": 4000}
    headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}
    async with httpx.AsyncClient(timeout=10) as client:
        for _ in range(5):
            response = await client.get(ALPACA_HISTORY, headers=headers, params=params)
            response.raise_for_status()
            page = response.json()
            for symbol, rows in (page.get("bars") or {}).items():
                if symbol in SYMBOLS:
                    bars = [bar_from_event(row) for row in rows]
                    engine.book.save_bars(symbol, [bar for bar in bars if valid_bar(bar)], historical=True)
            token = page.get("next_page_token")
            if not token:
                break
            params["page_token"] = token
            await asyncio.sleep(1)


def events(raw: str) -> list[dict]:
    try:
        decoded = json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise FeedError("Malformed IEX response · reconnecting") from exc
    if not isinstance(decoded, list) or any(not isinstance(event, dict) for event in decoded):
        raise FeedError("Malformed IEX response · reconnecting")
    for event in decoded:
        if event.get("T") == "error":
            code = event.get("code", 0)
            raise FeedError(f"IEX access unavailable (code {code})",
                            permanent=code in {401, 402, 403, 405, 409, 410})
    return decoded


def parse_event(engine: Engine, event: dict, at: int):
    symbol = event.get("S")
    if symbol not in SYMBOLS:
        return
    if event.get("T") == "t":
        accept_tick(engine, symbol, iso_ms(event["t"]), float(event["p"]), at)
    elif event.get("T") == "b":
        accept_bar(engine, symbol, bar_from_event(event), at)


async def alpaca_session(engine: Engine, ready, key: str, secret: str):
    async with connect(ALPACA_SOCKET, open_timeout=10, close_timeout=3) as socket:
        async with asyncio.timeout(10):
            events(await socket.recv())
            await socket.send(json.dumps({"action": "auth", "key": key, "secret": secret}))
            if not any(event.get("msg") == "authenticated" for event in events(await socket.recv())):
                raise FeedError("IEX authentication unavailable", permanent=True)
            await socket.send(json.dumps({"action": "subscribe", "trades": SYMBOLS, "bars": SYMBOLS}))
            receipt = events(await socket.recv())
            sub = next((event for event in receipt if event.get("T") == "subscription"), {})
            if any(not set(SYMBOLS).issubset(sub.get(channel, [])) for channel in ("trades", "bars")):
                raise FeedError("IEX subscription unavailable", permanent=True)
        ready()
        async for raw in socket:
            for event in events(raw):
                try:
                    parse_event(engine, event, now_ms())
                except (ValueError, TypeError, KeyError):
                    log.warning("Ignored malformed IEX event")
