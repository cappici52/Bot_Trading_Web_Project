"""Prospective evidence only. Neither source database is writable here."""
import asyncio
from contextlib import closing
import json
import logging
import math
import sqlite3
import time

import numpy as np

from .lab30 import DB as LAB, MODES, RULES
from .models import MINUTE
from .planner35 import DAY
from .replay35 import ROOT
from .strategy_forward import open_readonly

DB = ROOT.parent / "phase37" / "forward.sqlite"
PLANS = ROOT / "research.sqlite"
DAYS = (7, 30, 60, 90)
PROTOCOL = dict(version=1, checkpoints=list(DAYS), minClosed=50, minDays=20,
                fee=.001, slip=.0005, extraCost=.5, blockDays=7, draws=5000,
                primary="all_confirmed_35", maxInterrupted=0, lowerPercentile=2.5)


def proof(p, x, created, at):
    a, t, b = x["entryQuote"], x["trigger"], x["exitQuote"]
    for q, earliest in ((a, created+250), (t, a["at"]), (b, t["at"]+250)):
        event = q["event"]-q["offset"]
        if not (0 < q["bid"] < q["ask"] < math.inf and
                earliest <= min(event, q["received"]) and
                0 <= q["at"]-event <= 5000 and 0 <= q["at"]-q["received"] <= 5000):
            raise ValueError("Invalid evidence")
    fee, slip = PROTOCOL["fee"], PROTOCOL["slip"]
    entry, exit_price = a["ask"]*(1+slip), b["bid"]*(1-slip)
    units = p["units"]
    pnl = units*(exit_price*(1-fee)-entry*(1+fee))
    if not (a["seq"] < t["seq"] < b["seq"] and b["at"] == at and
            0 < units < math.inf and math.isfinite(pnl) and math.isclose(x["entry"], entry)
            and math.isclose(x["exit"], exit_price) and math.isclose(x["pnl"], pnl)):
        raise ValueError("Inconsistent outcome")
    gross = units*((b["bid"]+b["ask"])-(a["bid"]+a["ask"]))/2
    return pnl, gross-pnl


def summarize(trades, days, interrupted, invalid, pending):
    n = len(trades)
    daily = np.zeros((days, 2))
    for day, net, cost in trades:
        daily[day] += (net, 1)
    active = int(np.count_nonzero(daily[:, 1]))
    avg = daily[:, 0].sum()/n if n else None
    cost = sum(x[2] for x in trades)
    stress = avg-PROTOCOL["extraCost"]*cost/n if n else None
    ci = None
    block = PROTOCOL["blockDays"]
    if days >= 2*block and active >= 2:
        # Resample the same consecutive days across all symbols, including quiet days.
        rng = np.random.default_rng(37)
        starts = rng.integers(days, size=(PROTOCOL["draws"], math.ceil(days/block)))
        indices = (starts[:, :, None]+np.arange(block)).reshape(len(starts), -1)[:, :days] % days
        total, count = daily[indices].sum(axis=1).T
        if (count > 0).all():
            lo = PROTOCOL["lowerPercentile"]
            ci = np.percentile(total/count, [lo, 100-lo]).tolist()
    enough = n >= PROTOCOL["minClosed"] and active >= PROTOCOL["minDays"]
    if days < DAYS[-1]:
        status = "collecting"
    elif not enough or invalid or interrupted > PROTOCOL["maxInterrupted"] or pending:
        status = "incomplete"
    else:
        status = "positive" if ci and ci[0] > 0 and stress > 0 else "unproven"
    return dict(status=status, closed=n, active=active, mean=avg, stress=stress, ci=ci,
                wins=sum(net > 0 for _, net, _ in trades), cost=cost if n else None,
                interrupted=interrupted, invalid=invalid, pending=pending)


def outcomes(db, start, stop):
    trades = []
    pending = invalid = interrupted = holds = waiting = cancelled = 0
    last = None
    rows = db.execute("""
        WITH latest AS (SELECT plan,max(id) id FROM events35
                        WHERE at>=? AND at<? GROUP BY plan)
        SELECT p.created,p.plan,e.at,e.state,e.detail FROM plans35 p
        LEFT JOIN latest l ON l.plan=p.id LEFT JOIN events35 e ON e.id=l.id
        WHERE p.created>=? AND p.created<?""", (start, stop, start, stop))
    for created, plan, at, state, detail in rows:
        last = max(last or 0, at or created)
        if state == "CLOSED":
            try:
                net, cost = proof(json.loads(plan), json.loads(detail), created, at)
                trades.append(((at-start)//DAY, net, cost))
            except (KeyError, TypeError, ValueError, ArithmeticError):
                invalid += 1
        elif state == "HOLD":
            holds += 1
        elif state == "WAIT_CONFIRM":
            waiting += 1
        elif state in ("CANCELLED", "EXPIRED"):
            cancelled += 1
        elif state in ("TRACKING", "EXIT_PENDING"):
            pending += 1
        elif state == "INTERRUPTED":
            interrupted += 1
        else:
            invalid += 1
    days = math.ceil((stop-start)/DAY)
    return dict(summarize(trades, days, interrupted, invalid, pending),
                last=last, holds=holds, waiting=waiting, cancelled=cancelled)


def portfolios(db, start, stop):
    keys = [m+"."+r for m in MODES for r in RULES]
    first = last = None
    count = gap = 0
    dd = dict.fromkeys(keys, 0.)
    cursor = start
    for minute, at, bid, ask, raw in db.execute(
            "SELECT * FROM marks WHERE minute>=? AND minute<? ORDER BY minute",
            (start//MINUTE, stop//MINUTE)):
        values = json.loads(raw)
        if not (minute == at//MINUTE and 0 < bid < ask < math.inf
                and all(0 < values[k] < math.inf for k in keys)):
            raise ValueError("Invalid mark")
        if first is None:
            first, base, peak = at, values, values.copy()
        gap = max(gap, minute*MINUTE-cursor)
        cursor = (minute+1)*MINUTE
        count += 1
        last = at
        for k in keys:
            peak[k] = max(peak[k], values[k])
            dd[k] = max(dd[k], 1-values[k]/peak[k])
    result = dict(first=first, last=last, minutes=count, gap=max(gap, stop-cursor)//MINUTE,
                  coverage=count*MINUTE/(stop-start) if stop > start else None, rows=[])
    if count < 2:
        return result
    before = dict.fromkeys(keys, 0.)
    costs = before.copy()
    fills = before.copy()
    for k, at, action, raw in db.execute(
            "SELECT account,at,action,detail FROM journal WHERE at<=? ORDER BY at", (last,)):
        costs[k] = json.loads(raw)["cost"]
        if at <= first:
            before[k] = costs[k]
        elif action in ("BUY", "SELL"):
            fills[k] += 1
    returns = {k: values[k]/base[k]-1 for k in keys}
    for k in keys:
        result["rows"].append(dict(key=k, net=returns[k], drawdown=dd[k], fills=fills[k],
                                   cost=costs[k]-before[k],
                                   excess=returns[k]-returns[k.split(".")[0]+".hold"]))
    return result


def snapshot(start, stop, lab, plans):
    report = dict(stop=stop)
    for name, path, fn in (("btc", lab, portfolios), ("plans", plans, outcomes)):
        try:
            with closing(open_readonly(path)) as source:
                source.execute("BEGIN")
                report[name] = fn(source, start, stop)
                json.dumps(report[name], allow_nan=False)
        except (sqlite3.Error, ValueError, KeyError, TypeError, ArithmeticError):
            logging.exception("Unavailable Phase 37 source %s", name)
            report[name] = None
    return report


def update(now, path=DB, lab=LAB, plans=PLANS):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS protocol(id INTEGER PRIMARY KEY,start INTEGER,rules TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS reports(day INTEGER PRIMARY KEY,body TEXT)")
            db.execute("INSERT OR IGNORE INTO protocol VALUES(1,?,?)",
                       ((now//MINUTE+1)*MINUTE, json.dumps(PROTOCOL)))
        start, rules = db.execute("SELECT start,rules FROM protocol WHERE id=1").fetchone()
        if json.loads(rules) != PROTOCOL:
            raise ValueError("Protocol changed")
        reports = {d: json.loads(body) for d, body in db.execute("SELECT * FROM reports")}
        stop = max(start, min(start+DAYS[-1]*DAY, now//MINUTE*MINUTE))
        current = None
        for day in DAYS:
            end = start+day*DAY
            if end <= stop and day not in reports:
                row = snapshot(start, end, lab, plans)
                if row["plans"] is not None and row["btc"] is not None:
                    with db:
                        db.execute("INSERT OR IGNORE INTO reports VALUES(?,?)",
                                   (day, json.dumps(row, allow_nan=False)))
                    reports[day] = row
                if end == stop:
                    current = row
        if current is None:
            current = reports.get((stop-start)/DAY) or snapshot(start, stop, lab, plans)
        return dict(at=now, start=start, rules=PROTOCOL, reports=reports, current=current)


async def monitor37(state):
    while True:
        try:
            state.forward37 = await asyncio.to_thread(update, time.time_ns()//1_000_000)
        except Exception:
            logging.exception("Phase 37 unavailable")
            state.forward37 = None
        await asyncio.sleep(300)
