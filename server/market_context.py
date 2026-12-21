"""Read-only context. Futures observations never supply spot marks or execution prices."""
import asyncio
import math
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import httpx

from .accuracy import stats
from .engine import now_ms
from .market_data.binance import SYMBOLS, retry_delay

BASE = "https://fapi.binance.com/fapi/v1/"
TTL = 90_000


def parse_sample(data, symbol, field, at):
    if not isinstance(data, dict) or data.get("symbol") != symbol:
        raise ValueError("Unexpected symbol")
    stamp = data["time"]
    if type(stamp) is not int or not -1000 <= at - stamp <= 15_000:
        raise ValueError("Stale sample")
    if not isinstance(data[field], str):
        raise ValueError("Invalid sample")
    value = float(data[field])
    if not math.isfinite(value) or (field == "openInterest" and value < 0):
        raise ValueError("Invalid sample")
    return {"at": stamp, "value": value}


def event_risk(calendar, news, at):
    today = datetime.fromtimestamp(at / 1000, ZoneInfo("America/New_York")).date()
    today_iso = today.isoformat()
    tomorrow = (today + timedelta(days=1)).isoformat()
    dates = calendar["data"] if calendar and 0 <= at - calendar["checked"] <= 21_600_000 else []
    next_meeting = next(([a,b] for a,b in dates if b >= today_iso), None)
    recent = next((n for n in news if 0 <= at - n["published"] <= 7_200_000), None)
    risk = ("Recent Fed release" if recent else
            "Meeting today or tomorrow" if next_meeting and next_meeting[0] <= tomorrow else
            "Outside Fed window" if next_meeting and news else "Unavailable")
    return {"risk":risk, "meeting":next_meeting, "release":recent}


class MarketContext:
    def __init__(self, macro, feed):
        self.macro, self.feed = macro, feed
        self.samples = {}
        self.calendar, self.news = None, []
        self.blocked_until = 0

    async def poll(self, client):
        for symbol in SYMBOLS:
            for path, field in (("premiumIndex", "lastFundingRate"), ("openInterest", "openInterest")):
                if now_ms() < self.blocked_until:
                    return
                key = symbol, field
                try:
                    result = await client.get(BASE+path, params={"symbol": symbol})
                    if result.status_code in (401, 403, 451, 418, 429, 503):
                        self.samples.clear()
                        self.blocked_until = float("inf") if result.status_code in (401,403,451) else (
                            now_ms() + 1000*max(60, retry_delay(result.headers.get("Retry-After", ""))))
                        return
                    result.raise_for_status()
                    self.samples[key] = parse_sample(result.json(), symbol, field, now_ms())
                except (ValueError, KeyError, httpx.HTTPError, TypeError, OverflowError):
                    self.samples.pop(key, None)

    def snapshot(self, symbol, at):
        def get(field):
            row = self.samples.get((symbol,field))
            return row if row and -1000 <= at-row["at"] <= TTL else None
        return {"funding":get("lastFundingRate"), "interest":get("openInterest"),
                **event_risk(self.calendar, self.news, at)}

    async def run(self):
        async with httpx.AsyncClient(timeout=5) as client:
            while True:
                await self.poll(client)
                self.calendar = await self.macro.read("fed")
                self.news = await self.feed.get()
                await asyncio.sleep(60)


def compare_flow(path, symbol, frame, side):
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("""
            SELECT o.status,o.exit_reason,o.opened,o.pnl,o.side,l.imbalance,l.delta
            FROM setup_observations o JOIN setup_forecasts f USING(id)
            JOIN setup_liquidity l USING(id)
            WHERE l.imbalance IS NOT NULL AND l.delta IS NOT NULL
            AND (?='All' OR symbol=?) AND (?='All' OR frame=?) AND (?='All' OR side=?)
            ORDER BY o.id
        """, (symbol,symbol,frame,frame,side,side)).fetchall()
    aligned = [r for r in rows if (min(r["imbalance"],r["delta"]) > 0 if r["side"]=="BUY"
                                   else max(r["imbalance"],r["delta"]) < 0)]
    return {"baseline":stats(rows), "aligned":stats(aligned)}
