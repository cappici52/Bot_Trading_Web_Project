"""Retrospective timing and gap diagnostics. Never route prices to the simulator."""
from contextlib import closing

import httpx
import numpy as np
import pandas as pd

from .allocation_forward import daily_trend, WEIGHTS
from .engine import now_ms
from .horizon_history import archive, frame, request, sync
from .horizons import DAY, MINUTE, STYLES, SYMBOLS
from .paper.ledger import amount
from .strategy_forward import open_readonly

HOUR = 60*MINUTE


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
            result["gaps"].append(dict(start=start,end=end,moves=moves,
                impact=exposure(root,start,changes) if len(changes)==3 else None))
    return result
