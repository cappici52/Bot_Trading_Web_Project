"""Local, low-frequency official macro data. Never feeds execution."""
import asyncio
import calendar
import json
import math
import re
import time
from email.utils import parsedate_to_datetime
from datetime import date

import httpx

BLS = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
FED = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
SERIES = {"CES0000000001": "NFP", "LNS14000000": "Unemployment", "CUSR0000SA0": "CPI",
          "CUSR0000SA0L1E": "Core CPI"}


def releases(payload):
    if payload.get("status") != "REQUEST_SUCCEEDED":
        return {}
    results = payload["Results"]
    if isinstance(results, list):
        results = results[0]
    out = {}
    for series in results["series"]:
        name = SERIES.get(series["seriesID"])
        if not name:
            continue
        monthly = {}
        for row in series["data"]:
            if not re.fullmatch(r"M(0[1-9]|1[0-2])", row["period"]):
                continue
            index = int(row["year"]) * 12 + int(row["period"][1:]) - 1
            value = float(row["value"])
            if math.isfinite(value):
                monthly[index] = value
        values = []
        for index in sorted(monthly, reverse=True):
            value = monthly[index]
            if name != "Unemployment":
                prior = monthly.get(index - 1)
                if not prior:
                    continue
                value = value - prior if name == "NFP" else 100 * (value / prior - 1)
            values.append({"month": f"{index // 12}-{index % 12 + 1:02d}", "value": round(value, 2)})
        if values:
            out[name] = values[:5]
    return out


def meetings(html):
    sections = re.split(r"(20\d\d) FOMC Meetings", html)
    months = {m: i for i, m in enumerate(calendar.month_name) if m}
    months.update({m: i for i, m in enumerate(calendar.month_abbr) if m})
    dates = set()
    for year, body in zip(sections[1::2], sections[2::2]):
        for item in body.split("fomc-meeting__month")[1:]:
            match = re.search(r"<strong>([^<]+)</strong>.{0,250}?fomc-meeting__date[^>]*>\s*(\d{1,2})-(\d{1,2})(?!\d)", item, re.S)
            if not match:
                continue
            label, start, end = match.groups()
            parts = re.split(r"[/\-]", label.replace(".", ""))
            try:
                first = date(int(year), months[parts[0].strip()], int(start))
                last = date(int(year), months[parts[-1].strip()], int(end))
            except (ValueError, KeyError):
                continue
            if (last - first).days == 1:
                dates.add((first.isoformat(), last.isoformat()))
    return sorted(dates)


class Macro:
    def __init__(self, db):
        self.db = db
        self.lock = asyncio.Lock()
        db.execute("CREATE TABLE IF NOT EXISTS macro_cache (source TEXT PRIMARY KEY, checked INTEGER, payload TEXT)")

    async def read(self, key):
        async with self.lock:
            now = int(time.time())
            row = self.db.execute("SELECT checked,payload FROM macro_cache WHERE source=?", (key,)).fetchone()
            if row and now - row[0] < 21600:
                return json.loads(row[1])
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO macro_cache VALUES (?,?,'null')", (key, now))
            try:
                async with asyncio.timeout(12), httpx.AsyncClient(timeout=9) as client:
                    if key == "bls":
                        response = await client.post(BLS, json={"seriesid": list(SERIES)})
                    else:
                        response = await client.get(FED)
                    if response.status_code in (401, 403, 429, 451, 503):
                        retry = response.headers.get("Retry-After", "")
                        delay = 86400
                        if retry:
                            delay = max(delay, int(retry) if retry.isdecimal() else
                                        int(parsedate_to_datetime(retry).timestamp()) - now + 1)
                        with self.db:
                            self.db.execute("UPDATE macro_cache SET checked=? WHERE source=?", (now + delay, key))
                        return None
                    response.raise_for_status()
                    data = releases(response.json()) if key == "bls" else meetings(response.text)
                    result = {"checked": now * 1000, "data": data} if data else None
            except (httpx.HTTPError, TimeoutError, ValueError, KeyError, IndexError, TypeError, AttributeError):
                return None
            with self.db:
                self.db.execute("UPDATE macro_cache SET payload=? WHERE source=?", (json.dumps(result), key))
            return result
