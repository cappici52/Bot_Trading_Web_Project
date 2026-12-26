"""Observational event windows. No forecasts, strategy promotions or orders."""
from contextlib import closing
import math
import sqlite3
from statistics import fmean
from .edge_history import ROOT, open_readonly
from .horizons import SYMBOLS,DAY
from .news34 import DB,MINUTE,FEEDS,now_ms

MARKET = ROOT/"forward"/"feed.sqlite3"
HORIZONS = (15,60,240)


def window(db,s,start,n,at):
    if db is None or start+n*MINUTE>at:
        return None
    rows = db.execute("""SELECT time,open,high,low,close,received_at FROM market_candles
        WHERE source='Binance' AND venue='Binance Spot' AND currency='USDT'
        AND symbol=? AND timeframe='1m' AND closed=1 AND time>=? AND time<?
        ORDER BY time""",(s,start,start+n*MINUTE)).fetchall()
    if len(rows)!=n:
        return None
    for i,(t,o,h,l,c,received) in enumerate(rows):
        if (t!=start+i*MINUTE or received>at or not 57000<=received-t<=65000
                or not 0<l<=o<=h<math.inf or not l<=c<=h):
            return None
    base = rows[0][1]
    return dict(change=rows[-1][4]/base-1,
                adverse=min(r[3] for r in rows)/base-1,
                amplitude=(max(r[2] for r in rows)-min(r[3] for r in rows))/base)


def assess(db,seen,s,n,at):
    start = (seen//MINUTE+1)*MINUTE
    if at<start+(n+1)*MINUTE:
        return dict(status="pending")
    event = window(db,s,start,n,at)
    if not event:
        return dict(status="gap")
    control = window(db,s,start-DAY,n,at)
    return dict(status="paired" if control else "single",event=event,control=control)


def evaluate(db,times,at):
    # Collapse releases arriving together. Keep only disjoint four-hour windows.
    selected = []
    for seen in sorted(set(times)):
        if not selected or seen//MINUTE-selected[-1]//MINUTE>=max(HORIZONS):
            selected.append(seen)
    trials = []
    for seen in selected:
        trials.append(dict(seen=seen,markets={s:{str(n):assess(db,seen,s,n,at)
                                                 for n in HORIZONS} for s in SYMBOLS}))
    summary = {}
    for s in SYMBOLS:
        pairs = [x["markets"][s]["60"] for x in trials if x["markets"][s]["60"]["status"]=="paired"]
        summary[s] = dict(n=len(pairs),extraRange=fmean(r["event"]["amplitude"]-r["control"]["amplitude"]
                            for r in pairs) if pairs else None,
                          extraLoss=fmean(r["event"]["adverse"]-r["control"]["adverse"]
                            for r in pairs) if pairs else None)
    return dict(trials=trials[::-1],summary=summary)


def report(path=DB,market=MARKET):
    at = now_ms()
    with closing(open_readonly(path)) as db:
        feeds = {x["source"]:dict(x) for x in db.execute("SELECT * FROM feeds")}
        for key in FEEDS:
            row = feeds.setdefault(key,dict(source=key,state="unavailable"))
            if row["state"]=="ok" and at>row["due"]+2*MINUTE:
                row["state"]="stale"
        counts = dict(db.execute("SELECT kind,count(*) FROM events GROUP BY kind"))
        events = [dict(r) for name in FEEDS for r in db.execute(
            "SELECT * FROM events WHERE source=? ORDER BY published DESC LIMIT 20",(name,))]
        times = [r[0] for r in db.execute("SELECT seen FROM events WHERE kind='new' AND seen BETWEEN ? AND ?",
                                         (at-90*DAY,at))]
    try:
        with closing(open_readonly(market)) as db:
            result = evaluate(db,times,at)
    except (OSError,sqlite3.Error):
        result = evaluate(None,times,at)
    return dict(at=at,feeds=feeds,counts=counts,events=sorted(events,key=lambda e:-e["published"]),
                recent=sum(0<=at-t<=60*MINUTE for t in times),**result)
