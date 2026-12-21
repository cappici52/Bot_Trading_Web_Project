"""Small read-only cache of official monetary policy headlines."""
import asyncio
import re
import time
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree

import httpx

URL = "https://www.federalreserve.gov/feeds/press_monetary.xml"


def parse_feed(body, now):
    if len(body) > 512000 or b"<!DOCTYPE" in body.upper() or b"\x00" in body:
        raise ValueError("Invalid feed")
    items = []
    for item in ElementTree.fromstring(body).findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not re.fullmatch(r"https://www\.federalreserve\.gov/newsevents/pressreleases/monetary\d{8}[a-z]\.htm", link):
            continue
        try:
            date = parsedate_to_datetime(item.findtext("pubDate") or "")
            if date.tzinfo is None or date.timestamp() > now:
                continue
        except (ValueError, TypeError, OverflowError, OSError):
            continue
        items.append({"title": title[:300], "url": link, "published": int(date.timestamp() * 1000)})
    return sorted(items, key=lambda row: row["published"], reverse=True)[:3]


class FedFeed:
    def __init__(self):
        self.lock = asyncio.Lock()
        self.until = 0
        self.items = []

    async def get(self):
        async with self.lock:
            if time.monotonic() < self.until:
                return self.items
            self.items = []
            self.until = time.monotonic() + 3600
            try:
                async with asyncio.timeout(10), httpx.AsyncClient(timeout=6) as client:
                    async with client.stream("GET", URL) as response:
                        if response.status_code in (429, 503):
                            retry = response.headers.get("Retry-After", "")
                            if retry:
                                wait = int(retry) if retry.isdecimal() else parsedate_to_datetime(retry).timestamp() - time.time()
                                self.until = max(self.until, time.monotonic() + wait)
                        if response.status_code in (401, 403, 451):
                            self.until = float("inf")
                        response.raise_for_status()
                        data = bytearray()
                        async for chunk in response.aiter_bytes():
                            data.extend(chunk)
                            if len(data) > 512000:
                                return []
                        self.items = parse_feed(bytes(data), time.time())
            except (httpx.HTTPError, TimeoutError, ElementTree.ParseError, ValueError, OverflowError, OSError):
                pass
            return self.items
