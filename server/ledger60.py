"""Independent SQLite paper books. Only fresh, eligible Spot quotes can fill."""
import json
import math
from .archive59 import BTC, HELD, DAY, ID, ROOT as PRIOR
from .league import eligible

ROOT = PRIOR.parent/"phase60"
DB = ROOT/"paper.sqlite"
WEEK = 7*DAY
WINDOW = 17*3600000
CAPITAL = 10000.
BOOKS = "ABCDE"
SYMBOLS = (BTC, *HELD)
COST = .0015
RULES = json.dumps(dict(source=ID, capital=CAPITAL, window=WINDOW, cost=COST,
                        thresholds=[.4,.45], cap=.25, version=1))


def upcoming(at):
    # Tuesday UTC 00:00 (epoch Thursday); skip a closed entry window.
    last = (at//DAY-(at//DAY+2)%7)*DAY
    return last if at < last+WINDOW else last+WEEK


def init(db, at):
    db.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY, started INTEGER, rules TEXT);
        CREATE TABLE IF NOT EXISTS plans(slot INTEGER PRIMARY KEY, ready INTEGER, body TEXT);
        CREATE TABLE IF NOT EXISTS budgets(slot INTEGER, book TEXT, amount REAL, PRIMARY KEY(slot,book));
        CREATE TABLE IF NOT EXISTS trades(book TEXT, symbol TEXT, slot INTEGER,
          entered INTEGER, ask REAL, amount REAL, qty REAL, due INTEGER,
          exited INTEGER, bid REAL, proceeds REAL, PRIMARY KEY(book,symbol,slot));
    """)
    with db:
        db.execute("INSERT OR IGNORE INTO config VALUES(1,?,?)", (at,RULES))
    start, rules = db.execute("SELECT started,rules FROM config WHERE id=1").fetchone()
    if rules != RULES:
        raise ValueError("Paper protocol changed")
    return start


def save(db, slot, at, plan):
    if slot != upcoming(at) or at < slot-DAY:
        raise ValueError("Outside planning window")
    with db:
        db.execute("INSERT OR IGNORE INTO plans VALUES(?,?,?)",
                   (slot,at,json.dumps(plan,allow_nan=False)))


def load(db, slot):
    row = db.execute("SELECT ready,body FROM plans WHERE slot=?", (slot,)).fetchone()
    return (row[0], json.loads(row[1])) if row else (None,None)


def current(q, at, session, active):
    return (q is not None and q.symbol in SYMBOLS and q.symbol in active
            and 0 <= at-session < 30000 and session <= q.event_time <= at
            and session <= q.received_at <= at and q.event_time-q.received_at <= 1000
            and q.clock_offset_ms == 0 and q.sequence >= 0
            and all(math.isfinite(float(x)) for x in (q.ask,q.bid,q.ask_size,q.bid_size))
            and eligible(q,q.symbol,at))


def cash(db, book):
    return CAPITAL + db.execute(
        "SELECT coalesce(sum(coalesce(proceeds,0)-amount),0) FROM trades WHERE book=?",
        (book,)).fetchone()[0]


def execute(db, q, at, session, active):
    if not current(q, at, session, active):
        return
    slot = upcoming(at)
    with db:
        # Overdue exits remain pending until a real bid can absorb the entire position.
        for book, old, qty in db.execute(
                "SELECT book,slot,qty FROM trades WHERE symbol=? AND exited IS NULL AND due<=?",
                (q.symbol,q.event_time)).fetchall():
            if qty <= float(q.bid_size):
                db.execute("UPDATE trades SET exited=?,bid=?,proceeds=? WHERE book=? AND symbol=? AND slot=?",
                           (q.event_time,float(q.bid),qty*float(q.bid)*(1-COST),book,q.symbol,old))
        if at < slot:
            return
        ready, plan = load(db,slot)
        if plan is None or q.event_time < max(ready,slot)+250:
            return
        for book in BOOKS:
            targets = plan["targets"][book]
            if q.symbol not in targets:
                continue
            if db.execute("SELECT 1 FROM trades WHERE book=? AND (slot<? AND exited IS NULL OR "
                          "(symbol=? AND slot>=?) OR book='E')", (book,slot,q.symbol,slot)).fetchone():
                continue
            funds = cash(db,book)
            fraction = 1 if book=="E" else 1/len(HELD)
            if book=="D":
                fraction = min(fraction,.25/len(targets))
            db.execute("INSERT OR IGNORE INTO budgets VALUES(?,?,?)", (slot,book,funds*fraction))
            amount = db.execute("SELECT amount FROM budgets WHERE slot=? AND book=?", (slot,book)).fetchone()[0]
            qty = amount/(float(q.ask)*(1+COST))
            if 0 < amount <= funds+1e-8 and 0 < qty <= float(q.ask_size):
                db.execute("INSERT INTO trades VALUES(?,?,?,?,?,?,?,?,NULL,NULL,NULL)",
                           (book,q.symbol,slot,q.event_time,float(q.ask),amount,qty,
                            None if book=="E" else slot+WEEK))


def snapshot(db, quotes, at, session, active):
    live = {s:q for s,q in quotes.items() if current(q,at,session,active)}
    books = {}
    for book in BOOKS:
        funds = cash(db,book)
        positions = [dict(symbol=s,qty=qty,due=due,amount=amount,entered=t,
                          bid=float(live[s].bid) if s in live else None)
                     for s,qty,due,amount,t in db.execute(
                         "SELECT symbol,qty,due,amount,entered FROM trades WHERE book=? AND exited IS NULL",
                         (book,))]
        value = funds
        for p in positions:
            if p["bid"] is None:
                value = None
                break
            value += p["bid"]*p["qty"]
        n, wins = db.execute("SELECT count(*),coalesce(sum(proceeds>amount),0) FROM trades "
                             "WHERE book=? AND exited IS NOT NULL",(book,)).fetchone()
        books[book] = dict(cash=funds, value=value, positions=positions, closed=n, wins=wins)
    slot = upcoming(at)
    ready, plan = load(db,slot)
    recent = [dict(book=b,symbol=s,entered=t,ask=a,exited=e,bid=bid,pnl=pnl)
              for b,s,t,a,e,bid,pnl in db.execute(
                  "SELECT book,symbol,entered,ask,exited,bid,proceeds-amount FROM trades "
                  "ORDER BY coalesce(exited,entered) DESC,book,symbol LIMIT 30")]
    return dict(at=at, slot=slot, end=slot+WINDOW, capital=CAPITAL, ready=ready, plan=plan,
                recent=recent,
                books=books, fresh=sorted(live), missing=sorted(set(SYMBOLS)-live.keys()))
