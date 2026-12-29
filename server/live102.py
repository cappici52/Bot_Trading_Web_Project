"""Read-only research market groups for the Phase 15 desk."""
import asyncio
from contextlib import closing
import json
import sqlite3

from . import archive101
from .archive102 import NEW, PLAN, ROOT
from .book import Book
from .live100 import forward_stats
from .live101 import ExtraFeed, Observer, valid
from .market_data.binance import run_binance
from .plans100 import FAMILY, TICK


class ResearchMarkets:
    def __init__(self,feeds):
        self.feeds=feeds
        self.by_symbol={s:f for f in feeds for s in f.binance_symbols}
        self.binance_symbols=tuple(self.by_symbol)

    def assets(self,at):
        return [row for feed in self.feeds for row in feed.assets(at)]

    def market_bars(self,source,symbol,*args,**kwargs):
        return self.by_symbol[symbol].market_bars(source,symbol,*args,**kwargs)


async def connect(feed,delay):
    await asyncio.sleep(delay)
    await run_binance(feed)


def start(engine,stack,workers):
    ROOT.mkdir(exist_ok=True,parents=True)
    storage=Book(ROOT/"market.sqlite3")
    stack.enter_context(closing(storage.db))
    db=stack.enter_context(closing(sqlite3.connect(ROOT/"forward.sqlite3")))
    db.execute("PRAGMA journal_mode=WAL")
    feeds=[engine.extra]
    observers=[]
    for i in range(0,len(NEW),3):
        feed=ExtraFeed(engine,storage,dict(list(NEW.items())[i:i+3]))
        feeds.append(feed)
        obs=Observer(feed,db)
        obs.symbols=feed.binance_symbols
        obs.eligible=lambda q,s,t:valid(q,s,t,NEW)
        observers.append(obs)
        workers.append(asyncio.create_task(connect(feed,6+2*i),name=f"binance102-{i}"))
        workers.append(asyncio.create_task(obs.run(),name=f"plans102-{i}"))
    engine.extra=ResearchMarkets(feeds)
    return observers


def report():
    try:
        history=json.loads((ROOT/"report.json").read_text(encoding="utf8"))
        if history["plan"]!=PLAN or history["symbols"].keys()!=PLAN["ticks"].keys():
            history=None
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        history=None
    forward=forward_stats(archive101.ROOT/"forward.sqlite3")
    forward.update(forward_stats(ROOT/"forward.sqlite3",family=len(NEW)*FAMILY//len(TICK)))
    return dict(history=history,forward=forward)
