"""Retrospective timing and gap diagnostics. Never route prices to the simulator."""
from contextlib import closing

import json
import httpx
import numpy as np
import pandas as pd

from .allocation_forward import daily_trend, WEIGHTS
from .engine import now_ms
from .horizon_history import archive, frame, request, sync
from .horizon_models import features
from .horizons import DAY, MINUTE, STYLES, SYMBOLS
from .paper.ledger import amount
from .strategy_forward import open_readonly

HOUR = 60*MINUTE


def opportunities(db,start,end):
    """Count possible closed-bar BUY setups. Missing depth and execution are never replayed."""
    signals = {}
    for role,style in reversed(list(STYLES.items())):
        step = style.step
        first = start//step*step
        last = (end-1)//step*step
        count = 90 if role=="F" else 240
        count += (last-first)//step
        if count>20000:
            continue
        try:
            bars = [frame(db,s,style,last,count) for s in SYMBOLS]
        except ValueError:
            continue
        inputs = [features(b,bars[0],style) for b in bars]
        for f in inputs:
            f.index = f.index+step
        signals[role] = inputs
    result = {}
    for role in "ABCDE":
        relevant = [k for k in STYLES if k>=role]
        if any(k not in signals for k in relevant):
            continue
        total = 0
        valid = True
        for i,f in enumerate(signals[role]):
            f = f.loc[start:end-1]
            if f.empty:
                continue
            trends = pd.concat([signals[k][i].ema.reindex(f.index,method="ffill") for k in relevant],axis=1)
            if f.isna().any().any() or trends.isna().any().any():
                valid = False
                break
            votes = (trends>0).sum(axis=1)>=len(relevant)/2
            other = (f.rsi>=.45).astype(int)+(f.r3>0).astype(int)+(f.volume>=.8).astype(int)+votes.astype(int)
            total += int(((f.trend>0)&(f.ema>0)&(f.rsi<=.75)&(other>=3)).sum())
        if valid:
            result[role] = total
    return result


def timing(hourly):
    # Index is the UTC opening time. Use only previous completed BTC days.
    if len(hourly)<122*24 or not (np.diff(hourly.index)==HOUR).all():
        return None
    days = hourly.index[hourly.index%DAY==0]
    closes = hourly.iloc[:,0].loc[hourly.index%DAY==DAY-HOUR]
    slots = [d for d in days if d+5*HOUR in hourly.index and d-120*DAY in hourly.index]
    if len(slots)<2:
        return None
    targets = [WEIGHTS[daily_trend(closes.loc[:d-HOUR].tail(120))[2][-1]] for d in slots]
    check = STYLES["D"].settings()
    rate = (check.fee_bps+check.slippage_bps+check.spread_bps/2)/10000
    results = []
    for delay in (1,5):
        cash, units, prior = 10000.,np.zeros(3),None
        for day,w in zip(slots,targets):
            price = hourly.loc[day+delay*HOUR].to_numpy()[1:]
            if w!=prior:
                target = (cash+units@price)*w/3/price
                delta = (target-units)*price
                cash -= delta.sum()+np.abs(delta).sum()*rate
                units,prior = target,w
        results.append(float((cash+units@price)/100-100))
    return dict(days=len(slots),morning=results[0],noon=results[1],difference=results[1]-results[0])


def exposure(root, start, changes):
    impact = {}
    for role in STYLES:
        with closing(open_readonly(root/f"{role}.sqlite3")) as book:
            quantities = book.execute("SELECT symbol,sum(CASE WHEN side='BUY' THEN quantity ELSE -quantity END) "
                                      "FROM paper_fills WHERE received_at<? GROUP BY symbol",(start,))
            impact[role] = sum(float(amount(q))*changes[s] for s,q in quantities)
    return impact


def audit(root):
    with closing(open_readonly(root/"feed.sqlite3")) as desk:
        minutes = [m for m, in desk.execute("SELECT minute FROM marks WHERE role='A' ORDER BY minute")]
    gaps = [((a+1)*MINUTE,b*MINUTE) for a,b in zip(minutes,minutes[1:]) if b>a+1]
    result = dict(at=now_ms(),gaps=[],timing=None)
    with closing(archive(root)) as db, httpx.Client(timeout=12) as client:
        end = db.execute("SELECT min(t) FROM (SELECT max(t) AS t FROM bars WHERE interval='1h' GROUP BY symbol)").fetchone()[0]
        if end:
            try:
                hours = [frame(db,s,STYLES["D"],end+HOUR) for s in SYMBOLS]
                result["timing"] = timing(pd.concat([hours[0].close]+[h.open for h in hours],axis=1))
            except ValueError:
                pass
        budget,venue = 3,None
        for start,end in gaps:
            moves,changes = {},{}
            for s in SYMBOLS:
                count = (end-start)//MINUTE
                rows = db.execute("SELECT t,o,c FROM bars WHERE interval='1m' AND symbol=? AND t>=? AND t<? ORDER BY t",
                                  (s,start,end)).fetchall()
                if len(rows)<count and budget:
                    if venue is None:
                        venue = int(request(db,client,"time")["serverTime"])
                    if end<=venue:
                        seen = {r[0] for r in rows}
                        t = next(k for k in range(start,end,MINUTE) if k not in seen)
                        until = min(t+1000*MINUTE,end)
                        sync(db,client,STYLES["A"],until,(until-t)//MINUTE)
                        budget -= 1
                        rows = db.execute("SELECT t,o,c FROM bars WHERE interval='1m' AND symbol=? AND t>=? AND t<? ORDER BY t",
                                          (s,start,end)).fetchall()
                if len(rows)==count:
                    changes[s] = rows[-1][2]-rows[0][1]
                    moves[s] = 100*changes[s]/rows[0][1]
            db.execute("CREATE TABLE IF NOT EXISTS missed(start INTEGER,end INTEGER,report TEXT,PRIMARY KEY(start,end))")
            row = db.execute("SELECT report FROM missed WHERE start=? AND end=?",(start,end)).fetchone()
            if row:
                possible = json.loads(row[0])
            else:
                possible = opportunities(db,start,end)
                if len(possible)==5:
                    with db:
                        db.execute("INSERT OR IGNORE INTO missed VALUES(?,?,?)",(start,end,json.dumps(possible)))
            result["gaps"].append(dict(start=start,end=end,moves=moves,possible=possible,
                impact=exposure(root,start,changes) if len(changes)==3 else None))
    return result
