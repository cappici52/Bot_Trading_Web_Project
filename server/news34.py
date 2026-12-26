"""Background headline journal. Local research metadata only."""
import asyncio
from contextlib import closing
import logging
import sqlite3
import httpx
from .engine import now_ms
from .feeds34 import FEEDS,LIMIT,parse
from .horizons import ROOT as PRIOR, MINUTE
from .market_data.binance import retry_delay

ROOT = PRIOR.parent/"phase34"
DB = ROOT/"events.sqlite"


def init(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS feeds(
          source TEXT PRIMARY KEY,checked INTEGER,ok INTEGER,due INTEGER,state TEXT);
        CREATE TABLE IF NOT EXISTS events(
          url TEXT PRIMARY KEY,source TEXT,title TEXT,tag TEXT,published INTEGER,
          seen INTEGER,kind TEXT);
        CREATE INDEX IF NOT EXISTS recent ON events(seen DESC,published DESC);
    """)


def save(db,source,items,at,minutes):
    old = db.execute("SELECT ok FROM feeds WHERE source=?",(source,)).fetchone()
    with db:
        for item in items:
            delay = at-item["published"]
            if delay<0:
                raise ValueError("Future headline")
            kind = "initial" if not old or not old[0] else "late" if delay>60*MINUTE else "new"
            db.execute("INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?,?)",
                       (item["url"],source,item["title"],item["tag"],item["published"],at,kind))
        db.execute("INSERT OR REPLACE INTO feeds VALUES(?,?,?,?,?)",
                   (source,at,at,at+minutes*MINUTE,"ok"))


async def poll(db,client,source):
    at = now_ms()
    old = db.execute("SELECT due,ok FROM feeds WHERE source=?",(source,)).fetchone()
    if old and (old[0] is None or old[0]>at):
        return
    state,wait = "unavailable",30*MINUTE
    try:
        async with asyncio.timeout(20),client.stream("GET",FEEDS[source],follow_redirects=False) as response:
            if response.status_code in (401,403,451):
                state,wait = "blocked",None
            elif response.status_code in (429,503):
                state = "cooldown"
            if "Retry-After" in response.headers and wait is not None:
                wait = max(wait,int(retry_delay(response.headers["Retry-After"])*1000))
            response.raise_for_status()
            raw = bytearray()
            async for chunk in response.aiter_bytes():
                raw.extend(chunk)
                if len(raw)>LIMIT:
                    raise ValueError("Feed too large")
        seen = now_ms()
        items,minutes = parse(source,bytes(raw),seen)
        save(db,source,items,seen,max(minutes,(wait+MINUTE-1)//MINUTE))
        return
    except (httpx.HTTPError,TimeoutError,OSError,ValueError,SyntaxError,OverflowError):
        logging.warning("RSS %s %s",source,state)
    checked = now_ms()
    with db:
        db.execute("INSERT OR REPLACE INTO feeds VALUES(?,?,?,?,?)",
                   (source,checked,old[1] if old else None,checked+wait if wait is not None else None,state))


async def refresh(path=DB):
    path.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(path)) as db:
        init(db)
        async with httpx.AsyncClient(timeout=12,headers={"User-Agent":"PaperDeskLocalRSS/1.0"}) as client:
            for source in FEEDS:
                try:
                    await poll(db,client,source)
                except Exception:
                    logging.exception("RSS storage or feed error for %s",source)


async def monitor():
    while True:
        try:
            await refresh()
        except Exception:
            logging.exception("RSS worker unavailable")
        await asyncio.sleep(60)
