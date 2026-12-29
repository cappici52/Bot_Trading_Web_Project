"""Independent SQLite paper books. Only the verified live engine supplies quotes."""
import json
import math

from .journal35 import fresh
from .market_data.binance import SOURCE, SYMBOLS
from .planner35 import FEE, SLIP, DAY, HOUR, MINUTE
from .signals98 import BTC, STEP, allowed, scan, swing

CAPITAL = 10000.
DELAY = 250
TTL = 5000


def encode(x):
    return json.dumps(x,allow_nan=False,separators=(",",":"))


def initial():
    return dict(start=None,paused=False,books={k:dict(cash=CAPITAL,positions={},fees=0.,slip=0.,
                realized=0.,buys=0,sells=0) for k in "ABCD"},pending={},slots={},seen={},plans={},
                gaps=0,last=None)


def live(engine,now):
    quotes = {}
    if engine.feeds.get(SOURCE)!="Connected" or engine.halted:
        return quotes
    for s in SYMBOLS:
        q = engine.quote(s,now)
        if (fresh(q,s,now) and q.event_time>0 and q.sequence>0 and engine.liquidity(q,now)
                and q.event_time-q.clock_offset_ms<=now):
            quotes[s] = q
    return quotes


def value(book,quotes):
    total = book["cash"]
    for s,p in book["positions"].items():
        if s not in quotes:
            return None
        total += p["qty"]*float(quotes[s].bid)
    return total


def proof(q):
    return dict(event=q.event_time,received=q.received_at,seq=q.sequence,offset=q.clock_offset_ms,
                bid=float(q.bid),ask=float(q.ask),bidSize=float(q.bid_size),askSize=float(q.ask_size))


def later(q,order):
    return (q.sequence>order["seq"] and
            min(q.received_at,q.event_time-q.clock_offset_ms)>=order["at"]+DELAY)


def purchase(budget,q):
    return budget/(float(q.ask)*(1+SLIP)*(1+FEE))


class Race:
    def __init__(self,engine,now):
        self.engine,self.db = engine,engine.book.db
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS race98(id INTEGER PRIMARY KEY, data TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS journal98(id INTEGER PRIMARY KEY, at INTEGER NOT NULL,
            book TEXT, symbol TEXT, action TEXT, reason TEXT, detail TEXT);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO race98 VALUES(1,?)",(encode(initial()),))
            self.load()
            self.at = now
            self.cancel_buys("restart")
            self.log("*","*","SYSTEM","restart")
            self.save()
        self.ready = None
        self.last_save = now
        self.failure = False

    def load(self):
        self.data = json.loads(self.db.execute("SELECT data FROM race98 WHERE id=1").fetchone()[0])

    def save(self):
        self.db.execute("UPDATE race98 SET data=? WHERE id=1",(encode(self.data),))

    def log(self,k,s,action,reason,**extra):
        self.db.execute("INSERT INTO journal98(at,book,symbol,action,reason,detail) VALUES(?,?,?,?,?,?)",
                        (self.at,k,s,action,reason,encode(extra)))

    def cancel_buys(self,reason):
        for key,o in list(self.data["pending"].items()):
            if o["side"]=="BUY":
                self.log(key[0],key[1:],"CANCEL",reason)
                del self.data["pending"][key]
        self.data["plans"].clear()

    def pause(self,paused,at):
        with self.db:
            self.load()
            self.at = at
            self.data["paused"] = paused
            self.cancel_buys("pause")
            self.ready = None
            self.log("*","*","SYSTEM","pause" if paused else "resume")
            self.save()

    def buy(self,k,s,q,qty,rule,stop=None,until=None,plan=None):
        b = self.data["books"][k]
        raw = float(q.ask)
        price = raw*(1+SLIP)
        fee = price*qty*FEE
        amount = qty*price+fee
        if (s in b["positions"] or not 0<qty<=float(q.ask_size)
                or amount>b["cash"]+1e-8 or not math.isfinite(amount)):
            raise ValueError("Invalid paper purchase")
        b["cash"] = max(0.,b["cash"]-amount)
        b["fees"] += fee
        b["slip"] += (price-raw)*qty
        b["buys"] += 1
        pos = dict(qty=qty,entry=price,amount=amount,at=self.at,rule=rule,stop=stop,
                   until=until,plan=plan,seq=q.sequence)
        b["positions"][s] = pos
        self.log(k,s,"BUY",rule,qty=qty,price=price,fee=fee,stop=stop,until=until,
                 plan=plan,quote=proof(q))

    def start(self,quotes):
        if len(quotes)!=len(SYMBOLS):
            self.ready = None
            return
        if not self.ready or self.at-self.ready[BTC]["at"]>TTL:
            self.ready = {s:dict(at=self.at,seq=q.sequence) for s,q in quotes.items()}
            return
        if not all(later(q,self.ready[s]) for s,q in quotes.items()):
            return
        orders = [("C",BTC,CAPITAL)]+[("D",s,CAPITAL/3) for s in SYMBOLS]
        if any(purchase(amount,quotes[s])>float(quotes[s].ask_size) for _,s,amount in orders):
            return
        self.data["start"] = self.at
        self.log("*","*","SYSTEM","start")
        for k,s,amount in orders:
            self.buy(k,s,quotes[s],purchase(amount,quotes[s]),"hold")
        self.ready = None

    def queue(self,k,s,q,side,rule,**detail):
        self.data["pending"][k+s] = dict(at=self.at,seq=q.sequence,side=side,rule=rule,**detail)
        self.log(k,s,"WAIT",rule,side=side,quote=proof(q),**detail)

    def settle(self,key,o,q):
        k,s = key[0],key[1:]
        b = self.data["books"][k]
        if o["side"]=="BUY" and self.at-o["at"]>=TTL:
            self.log(k,s,"CANCEL","expired")
            del self.data["pending"][key]
            return
        if not q or not later(q,o):
            return
        if o["side"]=="SELL":
            p = b["positions"][s]
            qty = p["qty"]
            if qty>float(q.bid_size):
                return
            price = float(q.bid)*(1-SLIP)
            fee = qty*price*FEE
            proceeds = qty*price-fee
            pnl = proceeds-p["amount"]
            b["cash"] += proceeds
            b["realized"] += pnl
            b["fees"] += fee
            b["slip"] += qty*(float(q.bid)-price)
            b["sells"] += 1
            del b["positions"][s]
            self.log(k,s,"SELL",o["rule"],qty=qty,price=price,fee=fee,pnl=pnl,quote=proof(q))
        else:
            plan = o.get("plan")
            ask = float(q.ask)
            qty = plan["units"] if plan else purchase(o["budget"],q)
            if qty>float(q.ask_size):
                return
            if plan and (not allowed(plan,ask) or q.event_time>=plan["expires"] or
                         float(q.bid)<=plan["stop"]):
                self.log(k,s,"CANCEL","zone")
            elif qty*ask*(1+SLIP)*(1+FEE)>b["cash"]+1e-8:
                self.log(k,s,"CANCEL","cash")
            else:
                stop = None
                until = self.at+7*DAY
                if plan:
                    stop = plan["stop"]
                    until = self.at+{"day":3*HOUR,"swing":7*DAY,"position":30*DAY}[plan["style"]]
                    if plan["style"]=="day":
                        until = min(until,((q.event_time+7*HOUR)//DAY+1)*DAY-7*HOUR-q.clock_offset_ms)
                elif o["exit"]=="stop5":
                    stop = ask*.95
                self.buy(k,s,q,qty,o["rule"],stop,until,plan)
        del self.data["pending"][key]

    def exits(self,k,s,q):
        p = self.data["books"][k]["positions"].get(s)
        if not p or k+s in self.data["pending"] or q.sequence<=p["seq"]:
            return
        bid = float(q.bid)
        plan = p["plan"]
        why = ("stop" if p["stop"] and bid<=p["stop"] else
               "tp3" if plan and bid>=plan["targets"][2] else
               "timeout" if self.at>=p["until"] else None)
        if why:
            self.queue(k,s,q,"SELL",why)
        elif plan and bid>=plan["targets"][0] and bid-plan["trail"]>p["stop"]:
            p["stop"] = bid-plan["trail"]
            self.log(k,s,"TRAIL","tp1",stop=p["stop"],quote=proof(q))

    def hourly(self,s,q,quotes,cut):
        if cut<self.data["slots"].get(s,0):
            self.log("AB",s,"HOLD","cooldown",cut=cut,until=self.data["slots"][s])
            return
        signal,info,(weight,exit_rule),why = swing(self.engine.book,s,cut)
        if signal:
            self.data["slots"][s] = cut+7*DAY
        state = info["state"]
        for k in "AB":
            rule,w,exit_mode = "75-full",weight,exit_rule
            if k=="B" and state=="strong":
                rule,w,exit_mode = "73-stop5",.25,"stop5"
            elif k=="B" and state!="up":
                w,why = 0,"regime"
            b = self.data["books"][k]
            equity = value(b,quotes)
            blocked = ("pullback" if not signal else why if not w else "overlap"
                       if s in b["positions"] or k+s in self.data["pending"] else
                       "unavailable" if equity is None else None)
            if blocked:
                self.log(k,s,"HOLD",blocked,state=state,cut=cut,info=info)
            else:
                self.queue(k,s,q,"BUY",rule,budget=w*equity,exit=exit_mode,cut=cut,state=state)

    def relative(self,s,q,cut):
        if s==BTC or "B"+s in self.data["pending"] or s in self.data["books"]["B"]["positions"]:
            return
        plans = self.data["plans"]
        current = scan(self.engine.book,s,cut)
        old = plans.get(s)
        if old and (q.event_time>=old["expires"] or current["blocks"] or
                    old["style"]!=current["style"] or float(q.bid)<=old["stop"] or
                    float(q.bid)>=old["targets"][1]):
            del plans[s]
            self.log("B",s,"CANCEL","invalid",cut=cut)
            return
        if not old and current["possible"] and current["stronger"]:
            plans[s] = current
            self.log("B",s,"PLAN","89-stronger",plan=current)
        p = plans.get(s)
        if (p and current["market"]=="range" and current["possible"] and current["aligned"]
                and allowed(p,float(q.ask)) and q.event_time<p["expires"]):
            self.queue("B",s,q,"BUY","89-stronger",plan=p,cut=cut,state="range")
            del plans[s]
        else:
            self.log("B",s,"HOLD","confirm" if p else "filter",state=current["market"],cut=cut)

    def decide(self,s,q,quotes):
        venue = self.at+q.clock_offset_ms
        minute = venue//MINUTE*MINUTE
        if venue-minute>=30000 or q.event_time<minute:
            return
        # No catch-up fills. Evaluate closed candles only in the intended entry minute.
        for key,cut in (("hour",minute-MINUTE),("relative",(minute-MINUTE)//STEP*STEP)):
            if key=="hour" and cut%HOUR:
                continue
            if key=="relative" and (s==BTC or minute!=cut+MINUTE and s not in self.data["plans"]):
                continue
            if self.data["seen"].get(key+s,0)>=minute:
                continue
            try:
                if key=="hour":
                    self.hourly(s,q,quotes,cut)
                else:
                    self.relative(s,q,cut)
            except ValueError:
                self.log("*",s,"HOLD","history",cut=cut)
            self.data["seen"][key+s] = minute

    def tick(self,now):
        self.at = now
        self.load()
        if self.data["paused"]:
            return
        quotes = live(self.engine,now)
        before = encode(self.data)
        with self.db:
            last = self.data["last"]
            if last and now-last>15000:
                self.data["gaps"] += 1
                self.cancel_buys("gap")
                self.log("*","*","SYSTEM","gap",since=last)
            if len(quotes)==len(SYMBOLS):
                self.data["last"] = now if now-self.last_save>=5000 or last is None else last
            elif last and now-last>15000:
                self.data["last"] = None
            if not self.data["start"]:
                self.start(quotes)
            else:
                for key,o in list(self.data["pending"].items()):
                    self.settle(key,o,quotes.get(key[1:]))
                for s,q in quotes.items():
                    for k in "AB":
                        self.exits(k,s,q)
                    if BTC in quotes:
                        self.decide(s,q,quotes)
            if encode(self.data)!=before:
                self.save()
                self.last_save = now if self.data["last"]==now else self.last_save

    def snapshot(self,at,offset=0):
        self.load()
        quotes = live(self.engine,at)
        books = {}
        for k,b in self.data["books"].items():
            equity = value(b,quotes)
            books[k] = dict(b,equity=equity,net=None if equity is None else equity-CAPITAL)
        rows = [dict(dict(r),detail=json.loads(r["detail"])) for r in self.db.execute(
            "SELECT * FROM journal98 ORDER BY id DESC LIMIT 31 OFFSET ?",(offset,))]
        return dict(**{k:self.data[k] for k in ("paused","start","pending","plans","gaps","last")},
                    at=at,feed=self.engine.feeds[SOURCE],books=books,error=self.failure,
                    waiting=self.ready is not None,journal=rows[:30],more=len(rows)>30,
                    quotes={s:dict(**proof(q),valid=min(q.received_at,q.event_time-q.clock_offset_ms)+TTL)
                            for s,q in quotes.items()})
