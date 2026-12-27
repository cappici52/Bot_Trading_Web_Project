"""Prospective, independent $100-equivalent observations. Never a broker client."""
import json
import math
import sqlite3
from .league import eligible
from .research62 import (RULES, ROOT, SYMBOLS, FRAMES, HOLD, COST, MINUTE, allowed, groups,
                         summary)

DB = ROOT/"observations.sqlite"
STOP = ROOT/"PAUSE"
DELAY = RULES["delay"]
WINDOW = RULES["entryWindow"]


def init(db,at):
    db.row_factory = sqlite3.Row
    db.executescript("""
      PRAGMA journal_mode=WAL;
      CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY,start INTEGER,rules TEXT);
      CREATE TABLE IF NOT EXISTS scans(symbol TEXT,frame TEXT,end INTEGER,
          PRIMARY KEY(symbol,frame,end));
      CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,symbol TEXT,frame TEXT,
        anchor INTEGER,method TEXT,sign INTEGER,zone INTEGER,level REAL,risk REAL,
        signal INTEGER,ready INTEGER,state TEXT,entry REAL,opened INTEGER,protected INTEGER DEFAULT 0,
        trigger INTEGER,reason TEXT,exit REAL,closed INTEGER,net REAL,
        UNIQUE(symbol,frame,anchor,method,sign,zone));
      CREATE INDEX IF NOT EXISTS active ON events(symbol,state);
    """)
    rules = json.dumps(RULES,sort_keys=True)
    with db:
        db.execute("INSERT OR IGNORE INTO config VALUES(1,?,?)",(at,rules))
        start,raw = db.execute("SELECT start,rules FROM config").fetchone()
        if rules!=raw:
            raise ValueError("Protocol mismatch")
        db.execute("UPDATE events SET state='gap' WHERE state IN ('wait','open','exit')")
    return start


def record(db,start,end,data,at):
    if end<start or not 0<=at-end<WINDOW:
        return
    with db:
        for symbol,frames in data.items():
            for frame,(anchor,signals) in frames.items():
                if not db.execute("INSERT OR IGNORE INTO scans VALUES(?,?,?)",(symbol,frame,end)).rowcount:
                    continue
                for method,sign,zone,level,risk in signals:
                    db.execute("""INSERT OR IGNORE INTO events
                        (symbol,frame,anchor,method,sign,zone,level,risk,signal,ready,state)
                        VALUES(?,?,?,?,?,?,?,?,?,?,'wait')""",
                        (symbol,frame,anchor,method,sign,zone,float(level),float(risk),end,at+DELAY))


def valid(q,at,session,active):
    return (q.symbol in SYMBOLS and q.symbol in active and 0<=at-session<30000
            and session<=q.event_time<=at and session<=q.received_at<=at
            and q.event_time-q.received_at<=1000 and not q.clock_offset_ms
            and all(math.isfinite(float(v)) for v in (q.ask,q.bid,q.ask_size,q.bid_size))
            and eligible(q,q.symbol,at))


def expire(db,at,fresh):
    with db:
        db.execute("UPDATE events SET state='expired' WHERE state='wait' AND signal<=?",(at-WINDOW,))
        for symbol in set(SYMBOLS)-fresh:
            db.execute("UPDATE events SET state='gap' WHERE symbol=? AND state IN ('open','exit')",(symbol,))


def advance(db,q,at,session,active):
    if not valid(q,at,session,active):
        return
    event = min(q.event_time,q.received_at)
    with db:
        for row in db.execute("SELECT * FROM events WHERE symbol=? AND state IN ('wait','open','exit')",
                              (q.symbol,)).fetchall():
            sign,risk,key = row["sign"],row["risk"],row["id"]
            buy = sign==1
            if row["state"]=="wait":
                if at>=row["signal"]+WINDOW or event<row["ready"]:
                    continue
                price = float(q.ask if buy else q.bid)
                if RULES["notional"]/price>float(q.ask_size if buy else q.bid_size):
                    continue
                ok = (allowed(price,sign,risk,row["level"]) if row["method"]=="mean" else
                      abs(price-row["level"])<=risk/2 and risk>price*2*COST)
                if ok:
                    db.execute("UPDATE events SET state='open',entry=?,opened=? WHERE id=?",(price,at,key))
                else:
                    db.execute("UPDATE events SET state='rejected' WHERE id=?",(key,))
                continue
            if event<=row["opened"]:
                continue
            price = float(q.bid if buy else q.ask)
            entry = row["entry"]
            move = sign*(price-entry)
            if row["state"]=="exit":
                if event<row["trigger"]+DELAY or RULES["notional"]/entry>float(q.bid_size if buy else q.ask_size):
                    continue
                net = (move-COST*(entry+price))/entry
                db.execute("UPDATE events SET state='closed',exit=?,closed=?,net=? WHERE id=?",
                           (price,at,net,key))
                continue
            mean = row["method"]=="mean"
            target = sign*(row["level"]-entry) if mean else 2*risk
            stop = 2*COST*entry/(1-sign*COST) if row["protected"] else -risk
            reason = ("target" if move>=target else "stop" if move<=stop else
                      "timeout" if event>=row["opened"]+HOLD*MINUTE else None)
            if reason:
                db.execute("UPDATE events SET state='exit',trigger=?,reason=? WHERE id=?",(at,reason,key))
            elif not mean and not row["protected"] and move>=risk:
                db.execute("UPDATE events SET protected=1 WHERE id=?",(key,))


def report_live(db):
    data = groups()
    for r in db.execute("SELECT frame,method,sign,state,net FROM events"):
        data[r["frame"]][r["method"]]["BUY" if r["sign"]==1 else "SELL"].append(r)
    for methods in data.values():
        for sides in methods.values():
            for side,rows in sides.items():
                sides[side] = dict(summary([r["net"] for r in rows if r["state"]=="closed"]),
                    pending=sum(r["state"] in ("wait","open","exit") for r in rows),
                    gaps=sum(r["state"]=="gap" for r in rows),
                    skipped=sum(r["state"] in ("expired","rejected") for r in rows))
    scans = {f:dict(n=n,last=t) for f,n,t in db.execute(
        "SELECT frame,count(*),max(end) FROM scans GROUP BY frame")}
    recent = [dict(r) for r in db.execute("SELECT * FROM events ORDER BY id DESC LIMIT 20")]
    return dict(live=data,scans=scans,recent=recent)
