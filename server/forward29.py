"""Isolated weekly virtual ledger. Only market data is requested from Binance."""
import asyncio
from contextlib import closing
from decimal import Decimal
import json
import sqlite3
import httpx
import pandas as pd
from websockets.asyncio.client import connect
from .market_data.binance import SOURCE,VENUE,WS
from .market_data.types import Quote
from .league import eligible
from .catalog24 import get
from .history29 import DAY,WEEK,ROOT,fetch,now_ms
from .exposure29 import policy
from .study29 import qualified

SYMBOL = "BTCUSDT"
DB = ROOT/"paper.sqlite"
WINDOW = 300000


def journal(db):
    db.execute("""CREATE TABLE IF NOT EXISTS positions(
        rule TEXT,slot INTEGER,event INTEGER,received INTEGER,bid REAL,ask REAL,
        target REAL,delta REAL,fees REAL,cash REAL,units REAL,PRIMARY KEY(rule,slot))""")


def previous(db,key):
    return db.execute("SELECT target,cash,units FROM positions WHERE rule=? ORDER BY slot DESC LIMIT 1",
                      (key,)).fetchone() or (0.,10000.,0.)


def apply(db,panels,quote,slot,session,ready,targets,at):
    if (slot%(7*DAY)!=4*DAY or not slot<=session<=ready<=quote.event_time<=at<slot+WINDOW
            or at-session>=30000 or not eligible(quote,SYMBOL,at) or quote.clock_offset_ms):
        return
    bid,ask = float(quote.bid),float(quote.ask)
    with db:
        for key in qualified(panels):
            _,cash,units = previous(db,key)
            weight = targets[key]
            if not 0<=weight<=1:
                continue
            price = ask if weight*(cash+units*bid)>units*bid else bid
            fee = .0015
            # Target post-cost value at the trading side. No margin or shorting.
            delta = (weight*(cash+units*price)-units*price)/(price*(1+weight*fee*(1 if price==ask else -1)))
            if not -float(quote.bid_size)<=delta<=float(quote.ask_size):
                continue
            fees = abs(delta)*price*fee
            balance = cash-delta*price-fees
            if balance< -1e-7 or units+delta< -1e-10:
                continue
            db.execute("INSERT OR IGNORE INTO positions VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (key,slot,quote.event_time,quote.received_at,bid,ask,weight,delta,fees,
                        max(balance,0.),max(units+delta,0.)))


def active():
    with httpx.Client(timeout=10) as c:
        row = get(c,"exchangeInfo",symbol=SYMBOL)["symbols"][0]
        return row["symbol"]==SYMBOL and row["quoteAsset"]=="USDT" and row["status"]=="TRADING" and row["isSpotTradingAllowed"]


async def attempt(result):
    panels = result["panels"]
    keys = qualified(panels)
    t = now_ms()
    slot = t//DAY*DAY
    if not keys or slot<result["plan"]["release"] or slot%WEEK!=4*DAY or t-slot>=WINDOW:
        return
    with closing(sqlite3.connect(DB)) as db:
        journal(db)
        if db.execute("SELECT count(*) FROM positions WHERE slot=?",(slot,)).fetchone()[0]>=len(keys):
            return
        close = (await asyncio.to_thread(fetch,SYMBOL,slot-221*DAY,slot-2*DAY)).close
        targets = {}
        for k in keys:
            weight,_,units = previous(db,k)
            targets[k] = float(policy(close,pd.Index([slot]),weight,units>0).iloc[0][k])
        session = now_ms()
        if not await asyncio.to_thread(active):
            return
        ready = now_ms()
        async with connect(WS+"?streams=btcusdt@ticker",open_timeout=8,close_timeout=2) as ws:
            while now_ms()-session<20000:
                x = json.loads(await asyncio.wait_for(ws.recv(),6))["data"]
                at = now_ms()
                if x["s"]!=SYMBOL or x["e"]!="24hrTicker":
                    continue
                values = [Decimal(x[k]) for k in ("b","B","a","A")]
                if not all(v.is_finite() for v in values):
                    continue
                q = Quote(SYMBOL,SOURCE,VENUE,"USDT",x["E"],at,x["L"],*values)
                apply(db,panels,q,slot,session,ready,targets,at)
                if db.execute("SELECT count(*) FROM positions WHERE slot=?",(slot,)).fetchone()[0]>=len(keys):
                    return
