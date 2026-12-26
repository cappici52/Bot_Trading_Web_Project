"""Independent weekly BTC research accounts. No exchange order interface."""
import json
import math
import pandas as pd
from .history29 import ROOT as PRIOR, DAY, WEEK
from .exposure29 import policy
from .forward29 import SYMBOL, WINDOW
from .league import eligible

ROOT = PRIOR.parent/"phase30"
DB = ROOT/"lab.sqlite"
RULES = ("hold","trend","confirmed","dynamic","staged","vote")
MODES = ("strict","flex")
CAPITAL = 10000.
FEE, SLIP = .001, .0005


def monday(t):
    return (t//DAY-(t//DAY+3)%7)*DAY


def init(db,t):
    db.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY,started INTEGER,paused INTEGER);
    CREATE TABLE IF NOT EXISTS journal(
      slot INTEGER,account TEXT,at INTEGER,action TEXT,detail TEXT,
      PRIMARY KEY(slot,account));
    CREATE TABLE IF NOT EXISTS marks(
      minute INTEGER PRIMARY KEY,at INTEGER,bid REAL,ask REAL,values_json TEXT);
    CREATE TABLE IF NOT EXISTS reports(days INTEGER PRIMARY KEY,detail TEXT);
    """)
    with db:
        db.execute("INSERT OR IGNORE INTO config VALUES(1,?,0)",(t,))


def accounts(db):
    result = {}
    for mode in MODES:
        for rule in RULES:
            key = mode+"."+rule
            row = db.execute("SELECT detail FROM journal WHERE account=? ORDER BY slot DESC LIMIT 1",(key,)).fetchone()
            result[key] = json.loads(row[0]) if row else dict(cash=CAPITAL,units=0.,weight=0.,cost=0.,fees=0.,fills=0)
    return result


def pending(db,t):
    start = db.execute("SELECT started FROM config").fetchone()[0]
    first = monday(start)
    if start>=first+DAY:
        first += WEEK
    latest = db.execute("SELECT max(slot) FROM journal").fetchone()[0]
    return max(first,latest or first,monday(t))


def record(db,key,slot,t,action,state,**detail):
    db.execute("INSERT INTO journal VALUES(?,?,?,?,?)",
               (slot,key,t,action,json.dumps(dict(**state,**detail),allow_nan=False)))


def balances(state):
    return {k:state[k] for k in ("cash","units","weight","cost","fees","fills")}


def expire(db,t):
    start,paused = db.execute("SELECT started,paused FROM config").fetchone()
    first = monday(start)
    last = db.execute("SELECT max(slot) FROM journal").fetchone()[0]
    slot = last if last is not None else first+WEEK*(start>=first+DAY)
    if t<slot:
        return
    book = accounts(db)
    with db:
        while slot<=t:
            done = {x[0] for x in db.execute("SELECT account FROM journal WHERE slot=?",(slot,))}
            for key,state in book.items():
                if key in done:
                    continue
                if t>=slot+(WINDOW if key.startswith("strict") else DAY) or paused:
                    record(db,key,slot,t,"SKIP",balances(state),reason="expired" if not paused else "paused")
            slot += WEEK


def targets(close,slot,t,book):
    # Never observe a daily bar before its end, even in the dashboard preview.
    end = min(slot-DAY,t//DAY*DAY-DAY)
    base = min(slot-2*DAY,end)
    out = {}
    for mode in MODES:
        def signal(bar):
            row = policy(close.loc[:bar],pd.Index([bar+2*DAY]),
                         book[mode+".staged"]["weight"],book[mode+".confirmed"]["units"]>0).iloc[0]
            return dict(hold=1.,**{k:float(row[k]) for k in RULES[1:]},
                        votes=int(row.votes),regime=row.regime,vol=float(row.vol),crash=bool(row.crash),bar=bar)
        original = signal(base)
        check = signal(end) if mode=="flex" and t>=slot+WINDOW else original
        for rule in RULES:
            out[mode+"."+rule] = dict(original=original[rule],checked=check[rule],
                                      **{k:v for k,v in check.items() if k not in RULES})
    return out


def valid(q,t,session):
    return (q is not None and 0<=t-session<30000 and session<=q.event_time<=t
            and not q.clock_offset_ms and all(math.isfinite(v) for v in (q.ask,q.bid,q.bid_size,q.ask_size))
            and eligible(q,SYMBOL,t))


def plan(state,signal,q):
    bid,ask = float(q.bid),float(q.ask)
    cash,units = state["cash"],state["units"]
    mid = (bid+ask)/2
    current = units*mid/(cash+units*mid)
    a,b = signal["original"],signal["checked"]
    target = max(min(a,b),min(current,max(a,b)))
    buy = target>current
    price = (ask if buy else bid)*(1+SLIP if buy else 1-SLIP)
    delta = (target*(cash+units*price)-units*price)/(price*(1+target*FEE*(1 if buy else -1)))
    reason = "rule"
    if a!=b and target==current:
        reason = "changed"
    if abs(delta)*price<.01 or (delta>0)!=buy or target==current:
        delta = 0.
    return dict(target=target,delta=delta,price=price if delta else None,reason=reason,
                action=("BUY" if delta>0 else "SELL") if delta else "HOLD")


def settle(db,t,q,session,ready,slot,signals):
    if not valid(q,t,session) or not slot<=ready<=q.event_time-250 or monday(t)!=slot or t>=slot+DAY:
        return
    with db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT paused FROM config").fetchone()[0] or pending(db,t)!=slot:
            return
        done = {x[0] for x in db.execute("SELECT account FROM journal WHERE slot=?",(slot,))}
        for key,state in accounts(db).items():
            if key in done or (t>=slot+WINDOW and (key.startswith("strict") or ready<slot+WINDOW)):
                continue
            s = signals[key]
            if s["bar"]!=slot-(1 if t>=slot+WINDOW else 2)*DAY:
                continue
            trade = plan(state,s,q)
            action = trade.pop("action")
            d = trade["delta"]
            values = balances(state)
            if not -float(q.bid_size)<=d<=float(q.ask_size):
                action = "SKIP"
                trade["reason"] = "depth"
            elif trade["reason"]=="rule":
                price = trade["price"] or 0.
                fee = abs(d)*price*FEE
                cash,units = values["cash"]-d*price-fee,values["units"]+d
                if cash< -1e-7 or units< -1e-10:
                    raise ValueError("Negative balance")
                values.update(cash=max(0.,cash),units=max(0.,units),weight=trade["target"],
                              fills=values["fills"]+int(bool(d)),fees=values["fees"]+fee,
                              cost=values["cost"]+fee+abs(d)*abs(price-(float(q.ask)+float(q.bid))/2))
            record(db,key,slot,t,action,values,**trade,**s,bid=float(q.bid),ask=float(q.ask),
                   event=q.event_time,received=q.received_at,ready=ready)


def mark(db,t,q,session):
    if not valid(q,t,session):
        return
    values = {k:v["cash"]+v["units"]*float(q.bid) for k,v in accounts(db).items()}
    with db:
        db.execute("INSERT OR REPLACE INTO marks VALUES(?,?,?,?,?)",
                   (t//60000,t,float(q.bid),float(q.ask),json.dumps(values)))
