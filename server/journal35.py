"""Forward observations only. No order API, ledger fills or portfolio writes."""
import json
import math
from .league import eligible
from .market_data.binance import SYMBOLS
from .planner35 import FEE,SLIP,HOUR,DAY


def init(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS plans35(
       id INTEGER PRIMARY KEY, symbol TEXT, bar INTEGER, created INTEGER,
       plan TEXT, state TEXT, progress TEXT, UNIQUE(symbol,bar));
    CREATE UNIQUE INDEX IF NOT EXISTS live35 ON plans35(symbol)
       WHERE state IN ('WAIT_CONFIRM','TRACKING','EXIT_PENDING');
    CREATE TABLE IF NOT EXISTS events35(id INTEGER PRIMARY KEY, plan INTEGER, at INTEGER,
       state TEXT, detail TEXT);
    CREATE TABLE IF NOT EXISTS control35(id INTEGER PRIMARY KEY,paused INTEGER);
    INSERT OR IGNORE INTO control35 VALUES(1,0);
    """)


def encode(obj):
    return json.dumps(obj,allow_nan=False,separators=(",",":"))


def unpack(row):
    return dict(id=row["id"],symbol=row["symbol"],state=row["state"],
                plan=json.loads(row["plan"]),progress=json.loads(row["progress"]))


def log(db,row,at,state):
    db.execute("INSERT INTO events35(plan,at,state,detail) VALUES(?,?,?,?)",
               (row["id"],at,state,encode(row["progress"])))


def create(db,s,p):
    with db:
        if db.execute("SELECT paused FROM control35").fetchone()[0]:
            return None
        result = db.execute("""INSERT OR IGNORE INTO plans35(symbol,bar,created,plan,state,progress)
                             VALUES(?,?,?,?,?,'{}')""",(s,p["bar"],p["created"],encode(p),p["action"]))
        if not result.rowcount:
            return None
        row = dict(id=result.lastrowid,symbol=s,plan=p,state=p["action"],progress={})
        log(db,row,p["created"],row["state"])
        return row


def transition(db,row,state,at,**detail):
    updated = dict(row,state=state,progress={**row["progress"],**detail})
    with db:
        db.execute("UPDATE plans35 SET state=?,progress=? WHERE id=?",
                   (state,encode(updated["progress"]),row["id"]))
        log(db,updated,at,state)
    row.update(updated)


def active(db):
    return [unpack(x) for x in db.execute(
        "SELECT * FROM plans35 WHERE state IN ('WAIT_CONFIRM','TRACKING','EXIT_PENDING')")]


def fresh(q,s,at):
    return (s in SYMBOLS and q is not None and
            all(math.isfinite(v) for v in (q.bid,q.ask,q.bid_size,q.ask_size))
            and eligible(q,s,at) and q.event_time-q.clock_offset_ms<=at)


def advance(db,row,q,at,confirmed):
    """The caller supplies only session-verified Binance quotes; transitions need later events."""
    if not fresh(q,row["symbol"],at):
        return
    p,x,state = row["plan"],row["progress"],row["state"]
    bid,ask = float(q.bid),float(q.ask)
    event = q.event_time-q.clock_offset_ms
    if event<p["created"] or q.received_at<p["created"]:
        return
    proof = dict(at=at,event=q.event_time,offset=q.clock_offset_ms,received=q.received_at,
                 seq=q.sequence,bid=bid,ask=ask)
    if state=="WAIT_CONFIRM":
        if at>=p["expires"]:
            transition(db,row,"EXPIRED",at)
        elif bid<=p["stop"] or bid>=p["targets"][1] or confirmed=="cancel":
            transition(db,row,"CANCELLED",at)
        elif (confirmed=="yes" and min(event,q.received_at)>=p["created"]+250
              and p["zone"][0]<=ask<=p["entry"] and float(q.ask_size)>=p["units"]):
            until = at+{"day":3*HOUR,"swing":7*DAY,"position":30*DAY}[p["style"]]
            if p["style"]=="day":
                until = min(until,((at+7*HOUR)//DAY+1)*DAY-7*HOUR)
            transition(db,row,"TRACKING",at,entry=ask*(1+SLIP),entryQuote=proof,stop=p["stop"],
                       reached=0,until=until)
    elif state=="TRACKING" and q.sequence>x["entryQuote"]["seq"]:
        reached = sum(bid>=target for target in p["targets"])
        reason = ("stop" if bid<=x["stop"] else "tp3" if reached==3 else "time" if at>=x["until"] else None)
        if reason:
            transition(db,row,"EXIT_PENDING",at,trigger=proof,reason=reason,reached=max(x["reached"],reached))
        else:
            stop = max(x["stop"],bid-p["trail"]) if max(reached,x["reached"]) else x["stop"]
            if reached>x["reached"] or stop>x["stop"]:
                transition(db,row,state,at,stop=stop,reached=max(reached,x["reached"]),last=proof)
    elif state=="EXIT_PENDING" and min(event,q.received_at)>=x["trigger"]["at"]+250:
        if q.sequence>x["trigger"]["seq"] and float(q.bid_size)>=p["units"]:
            price = bid*(1-SLIP)
            pnl = p["units"]*(price*(1-FEE)-x["entry"]*(1+FEE))
            transition(db,row,"CLOSED",at,exit=price,exitQuote=proof,pnl=pnl)


def compact_page(db, offset):
    """Read only frozen scan context and outcomes for the local evidence table."""
    rows = db.execute("""SELECT id,symbol,state,json_extract(plan,'$.scale'),
                         json_extract(plan,'$.state'),json_extract(progress,'$.pnl')
                         FROM plans35 ORDER BY id DESC LIMIT 2000 OFFSET ?""", (max(0, offset),))
    return dict(stats=[dict(total=db.execute("SELECT count(*) FROM plans35").fetchone()[0])],
                journal=[dict(id=i, symbol=s, state=status, plan=dict(scale=scale, state=market),
                              progress=dict(pnl=net)) for i,s,status,scale,market,net in rows])


def stats(db):
    return [dict(x) for x in db.execute("""
        SELECT json_extract(plan,'$.style') AS style,
               CAST(json_extract(plan,'$.score')/10 AS INTEGER)*10 AS band,
               count(*) AS total,
               sum(state='CLOSED') AS completed,
               sum(state='INTERRUPTED') AS gaps,
               sum(CASE WHEN state='CLOSED' THEN json_extract(progress,'$.pnl')>0 ELSE 0 END) AS wins,
               sum(CASE WHEN state='CLOSED' THEN json_extract(progress,'$.pnl') END) AS pnl,
               sum(CASE WHEN state='CLOSED' THEN json_extract(progress,'$.reached')>=1 ELSE 0 END) AS tp1
        FROM plans35 GROUP BY style,band ORDER BY style,band DESC""")]
