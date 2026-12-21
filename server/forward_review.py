"""Read-only Phase 15 diagnostics. No writes to study ledgers or strategy settings."""
import asyncio
import json
import logging
import os
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path

import numpy as np

from .allocation_forward import DAY, MINUTE, PROTOCOL
from .market_data.binance import SOURCE, SYMBOLS, VENUE
from .paper.ledger import amount
from .research_history import HOUR
from .shadow import expectancy_interval
from .strategy_forward import open_readonly

DAYS = (7,14,30,60,90)
TRADES = (30,50,100)
ROOT = Path(__file__).resolve().parents[1]


def closed_rounds(fills):
    held, pnl = defaultdict(int), defaultdict(int)
    trades = []
    for f in fills:
        s = f["symbol"]
        held[s] += f["quantity"] if f["side"]=="BUY" else -f["quantity"]
        if held[s]<0:
            raise ValueError("Incomplete fill history")
        pnl[s] += f["pnl"] or 0
        if not held[s]:
            trades.append(dict(at=f["at"],symbol=s,net_pnl=float(amount(pnl.pop(s)))))
    return trades


def trade_stats(trades):
    n = len(trades)
    return dict(count=n,win=100*sum(t["net_pnl"]>0 for t in trades)/n if n else None,
                mean=sum(t["net_pnl"] for t in trades)/n if n else None,
                interval=expectancy_interval(trades))


def review(start, capital, marks, decisions, fills, gaps):
    trades = closed_rounds(f for f in fills if f["at"]<=marks[-1][0])
    peak = capital
    dd = 0.
    daily, milestones = {}, {}
    first = 0
    for at,active,passive in marks:
        peak = max(peak,active)
        dd = max(dd,100*(1-active/peak))
        while first<len(decisions) and decisions[first][0]<=at:
            first += 1
        record = dict(at=at,active=100*(active/capital-1),passive=100*(passive/capital-1),dd=dd,observed=first)
        daily[at//DAY] = record
        for n in DAYS:
            if n not in milestones and at>=start+n*DAY and first>=n:
                milestones[n] = record

    def assess(row):
        at = row["at"]
        done = [t for t in trades if t["at"]<=at]
        stats = trade_stats(done)
        regimes = len({state for stamp,state in decisions if stamp<=at})
        exits = len({t["at"]//DAY for t in done})
        missing = sum(stamp<=at for stamp in gaps)
        level = "early"
        if len(done)>=30 and exits>=10 and row["observed"]>=14 and regimes>=2:
            level = "developing"
            if len(done)>=50 and exits>=20 and row["observed"]>=30 and regimes==3 and not missing:
                level = "broader"
        issues = []
        if level=="early":
            issues.append("sample")
        if missing:
            issues.append("gaps")
        if row["active"] < row["passive"]:
            issues.append("behind")
        if row["active"]<0:
            issues.append("negative")
        if row["dd"]>=10:
            issues.append("drawdown")
        if stats["interval"] and stats["interval"][0]<=0:
            issues.append("uncertain")
        if done and stats["mean"]<=0:
            issues.append("loss")
        return dict(**row,**stats,level=level,issues=issues,regimes=regimes,exits=exits,gaps=missing)

    history = [assess(row) for row in reversed(list(daily.values()))]
    return dict(started=start,daily=history,days={n:assess(milestones[n]) if n in milestones else None for n in DAYS},
                trades={n:dict(at=trades[n-1]["at"],**trade_stats(trades[:n])) if len(trades)>=n else None
                        for n in TRADES})


def challenger(path, decisions, end):
    """Parallel research: compare the same targets with a 1% EMA separation gate.

    Only closed 4h returns after a recorded decision are eligible. No broker or simulated orders.
    """
    step = 4*HOUR
    start = (decisions[0][0]//step+1)*step
    end = end//step*step
    result = dict(bars=0,filtered=0,baseline=None,candidate=None)
    if start>=end:
        return result
    with closing(open_readonly(path)) as db:
        panel = []
        for s in SYMBOLS:
            rows = db.execute("SELECT time,open,close FROM market_candles WHERE source=? AND venue=? "
                              "AND symbol=? AND timeframe='4h' AND closed=1 AND currency='USDT' "
                              "AND time>=? AND time<? ORDER BY time",(SOURCE,VENUE,s,start,end)).fetchall()
            if [r[0] for r in rows]!=list(range(start,end,step)):
                return result
            panel.append([(r[1],r[2]) for r in rows])
    prices = np.stack(panel,axis=1)
    if not np.isfinite(prices).all() or prices.min()<=0:
        return result
    cash = np.ones(2)
    units = np.zeros((2,len(SYMBOLS)))
    previous = [0.,0.]
    index = 0
    cfg = PROTOCOL["settings"]
    fee = (cfg["fee_bps"]+cfg["slippage_bps"]+cfg["spread_bps"]/2)/10000
    for stamp,bar in zip(range(start,end,step),prices,strict=True):
        while index+1<len(decisions) and decisions[index+1][0]<stamp:
            index += 1
        at,signal = decisions[index]
        if stamp-at>DAY:
            return dict(bars=0,filtered=0,baseline=None,candidate=None)
        weight = signal["active"]
        gated = 0. if abs(signal["fast"]/signal["slow"]-1)<.01 else weight
        result["filtered"] += int(gated!=weight)
        for i,w in enumerate((weight,gated)):
            if w!=previous[i]:
                opening = bar[:,0]
                equity = cash[i]+units[i] @ opening
                target = equity*w/len(opening)/opening
                amounts = (target-units[i])*opening
                cash[i] -= amounts.sum()+np.abs(amounts).sum()*fee
                units[i] = target
                previous[i] = w
    values = cash+units @ prices[-1,:,1]
    result.update(bars=len(prices),baseline=100*(values[0]-1),candidate=100*(values[1]-1))
    return result


def build(path):
    root = path.parent/(path.name+".phase15")
    with closing(open_readonly(root/"study.sqlite3")) as db:
        db.execute("BEGIN")
        raw,start = db.execute("SELECT config,started FROM protocol").fetchone()
        if not start or json.loads(raw)!=PROTOCOL:
            return None
        marks = db.execute("SELECT at,active,passive FROM marks ORDER BY minute").fetchall()
        if not marks:
            return None
        end = marks[-1][0]
        evidence = [(t,json.loads(raw)) for t,raw in db.execute(
            "SELECT at,evidence FROM decisions WHERE at<=? ORDER BY at",(end,))]
        gaps = [r[0] for r in db.execute("SELECT started FROM gaps WHERE started<=?",(end,))]
    if not evidence:
        return None
    with closing(open_readonly(root/"active.sqlite3")) as db:
        fills = db.execute("SELECT f.symbol,f.quantity,f.side,f.pnl,q.recorded_at AS at "
                           "FROM paper_fills f JOIN study_quotes q ON q.fill_id=f.id "
                           "WHERE q.recorded_at<=? ORDER BY f.id",(end,)).fetchall()
    report = review(start,PROTOCOL["settings"]["usdt_capital"],marks,
                    [(t,d["regime"]) for t,d in evidence],fills,gaps)
    report["research"] = challenger(path,evidence,end)
    return report


def refresh(path, mirror=None):
    report = build(path)
    if not report:
        return
    payload = json.dumps(report,allow_nan=False)
    for output in [path.with_suffix(".review.json"),mirror]:
        if output:
            output.parent.mkdir(exist_ok=True)
            temp = output.with_name(output.name+f".{os.getpid()}.tmp")
            temp.write_text(payload,encoding="utf8")
            temp.replace(output)


async def monitor(path,mirror=None):
    while True:
        try:
            await asyncio.to_thread(refresh,path,mirror)
        except (OSError,sqlite3.Error,ValueError,TypeError,KeyError,ArithmeticError):
            logging.exception("Forward review unavailable")
        await asyncio.sleep(60)


if __name__=="__main__":
    # Temporary read-only companion for a server started before reviews were installed.
    from http.client import HTTPConnection
    from time import sleep

    while True:
        client = HTTPConnection("127.0.0.1",8778,timeout=5)
        try:
            client.request("GET","/api/health")
            status = json.loads(client.getresponse().read())
            if not status.get("paper_only") or "forward-reviews" in status["workers"]:
                break
        except (OSError,ValueError,KeyError):
            break
        finally:
            client.close()
        try:
            refresh(ROOT/"data"/"phase15.sqlite3",ROOT/"web"/"dist"/"api"/"forward-review")
        except (OSError,sqlite3.Error,ValueError,TypeError,KeyError,ArithmeticError):
            logging.exception("Forward review unavailable")
        sleep(60)
