"""Read-only planner audit with isolated persistent minute history."""
import argparse
import asyncio
from contextlib import closing
import logging
import sqlite3

import httpx

from . import phase69
from .gap_recovery import Archive
from .market_data.binance import SYMBOLS
from .meta_history import atomic, execution_lock
from .planner35 import MINUTE
from .recovery91 import review, stats, valid

ROOT = phase69.LIVE.parent/"phase91"
REPORT = ROOT/"report.json"
CACHE = ROOT/"minutes.sqlite"
WEB = ROOT.parents[1]/"web"
GROUPS = ("forward","recovered","unconfirmed","held")


def cooldown(db,at):
    return db.execute("SELECT max(until_ms) FROM cooldown WHERE until_ms>?",(at,)).fetchone()[0]


def preserve(db,bars,at):
    # Persist observed closed candles even after upstream rolling caches evict them.
    for s,path in bars.items():
        saved = set()
        for t,o,h,l,c in db.execute("SELECT t,o,h,l,c FROM bars WHERE symbol=? AND step=? AND t+?<=?",
                                    (s,MINUTE,MINUTE,at)):
            saved.add(t)
            path[t] = (o,h,l,c)
        with db:
            db.executemany("INSERT OR IGNORE INTO bars VALUES(?,?,?,?,?,?,?,?)",
                           ((s,MINUTE,t,*b,None) for t,b in path.items()
                            if t not in saved and t%MINUTE==0 and t+MINUTE<=at and valid(b)))


def recover(archive,bars,items,at):
    # Prioritize actual entries. Never bridge a missing minute by interpolation.
    seen = set()
    for r in sorted(items,key=lambda v:GROUPS.index(v["group"])):
        if not archive.remaining:
            break
        if r["outcome"]!="gap":
            continue
        s,t = r["symbol"],r["missing"]
        if s not in SYMBOLS or s in seen or t in bars[s]:
            continue
        seen.add(s)
        end = min(at//MINUTE*MINUTE,t+1000*MINUTE)
        for u in range(t+MINUTE,end,MINUTE):
            if u in bars[s]:
                end = u
                break
        if end>t:
            for stamp,o,h,l,c in archive.read(s,MINUTE,t,end):
                bars[s][stamp] = (o,h,l,c)


def run(fill=False):
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"audit"):
        at,rows,bars = phase69.snapshot()
        with closing(sqlite3.connect(CACHE)) as db, httpx.Client(timeout=10) as client:
            archive = Archive(db,client,at)
            preserve(db,bars,at)
            items = review(at,rows,bars)
            wait = cooldown(db,at)
            for path in (phase69.CACHE,phase69.LIVE.parent/"phase15.recovery.sqlite3"):
                if path.exists():
                    with closing(phase69.open_readonly(path)) as other:
                        wait = max(wait or 0,cooldown(other,at) or 0) or None
            if fill and not wait and any(r["outcome"]=="gap" for r in items):
                recover(archive,bars,items,at)
                items = review(at,rows,bars)
                wait = cooldown(db,at)
        groups = {k:stats([r for r in items if r["group"]==k]) for k in GROUPS}
        kept = {r["id"] for r in phase69.distinct([r for r in items if r["group"]=="held"])}
        for r in items:
            r["distinct"] = r["id"] in kept
        report = dict(at=at,groups=groups,distinct=stats([r for r in items if r["distinct"]]),
                      cooldown=wait,items=items[::-1])
        atomic(REPORT,report)
        return report


async def monitor(bridge=False):
    while True:
        try:
            if bridge:
                async with httpx.AsyncClient(trust_env=False,timeout=5) as client:
                    response = await client.get("http://127.0.0.1:8798/api/recovery91")
                    if response.status_code!=404:
                        return
            report = await asyncio.to_thread(run,True)
            if bridge and (WEB/"dist").is_dir():
                atomic(WEB/"dist"/"study91.json",report)
        except httpx.HTTPError:
            if bridge:
                return
            logging.exception("Recovery service unavailable")
        except Exception:
            logging.exception("Phase 91 review unavailable")
        await asyncio.sleep(300)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--recover",action="store_true")
    parser.add_argument("--bridge",action="store_true")
    args = parser.parse_args()
    if args.bridge:
        with execution_lock(ROOT/"bridge"):
            asyncio.run(monitor(True))
    else:
        report = run(args.recover)
        public = WEB/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study91.json",report)
        print(report["groups"],report["cooldown"])
