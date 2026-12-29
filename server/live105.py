"""Forward 2R observations with independent clocks, no access to order methods."""
import asyncio
from collections import Counter, defaultdict
from contextlib import closing
import json
import sqlite3

from .live100 import arm, candles, create, signal, transition
from .live104 import Noon, NOON
from .phase105 import ROOT, PLAN, score
from .plans100 import DAY, M


def step(p,book,q,at):
    bid,ask=float(q.bid),float(q.ask)
    level,risk=p["level"],p["risk"]
    if p["stage"]=="open":
        reason=("sl" if bid<=p["stop"] else "target" if bid>=level+2*risk
                else "time" if at>=p["until"] else None)
        if reason:
            p["reason"]=reason
            arm(p,q,at,"closing")
        return
    if p["stage"]!="waiting" or p["kind"]=="break":
        previous=p["stage"]
        transition(p,book,q,at)
        if previous=="ready" and p["stage"]=="waiting" and p["kind"]=="retest":
            p["stage"]="expired"
        return
    if at>=p["expires"]:
        p["stage"]="expired"
        return
    if "breakAt" not in p:
        if signal(p,book,at) and abs(ask-level)<=risk*.5:
            p["breakAt"]=p["checked"]
        return
    if bid<=p["stop"]:
        p["stage"]="expired"
        return
    end=at//(5*M)*(5*M)
    if end<=p["checked"]:
        return
    if end!=p["checked"]+5*M or at-end>=M:
        p["stage"]="gap"
        return
    try:
        bar=candles(book,p["symbol"],"5m",end,1)[0]
    except ValueError:
        return
    p["checked"]=end
    if bar.low<=p["stop"]:
        p["stage"]="expired"
    elif bar.low<=level<bar.close and bar.close>bar.open:
        if abs(ask-level)<=risk*.5:
            arm(p,q,at,"ready")
        else:
            p["stage"]="expired"


class Trial(Noon):
    step=staticmethod(step)

    def schedule(self,at):
        cut=at//DAY*DAY
        if at-cut<M:
            yield "1d",cut
        yield from super().schedule(at)

    def generate(self,s,frame,cut,at):
        noon=cut%DAY==NOON
        session="12" if noon else "07"
        templates=create(self.engine.book,s,frame,cut-cut%DAY,self.tick_size(s))
        return [dict(p,key=f"{s}/1d/{session}-{k}",cut=cut,activation=at,kind=k,session=session)
                for p in templates if p["key"]==s+"/1d/BREAKOUT" for k in ("break","retest")]


def start(originals,stack,workers):
    ROOT.mkdir(exist_ok=True,parents=True)
    db=stack.enter_context(closing(sqlite3.connect(ROOT/"forward.sqlite3")))
    db.execute("PRAGMA journal_mode=WAL")
    observers=[Trial(w,db) for w in originals]
    for i,worker in enumerate(observers):
        workers.append(asyncio.create_task(worker.run(),name=f"trial105-{i}"))
    return observers


def report():
    history={}
    try:
        data=json.loads((ROOT/"report.json").read_text(encoding="utf8"))
        if data["plan"]==PLAN:
            history=data["symbols"]
    except (OSError,ValueError,KeyError,TypeError):
        pass
    current={}
    counts=defaultdict(Counter)
    results=defaultdict(list)
    with closing(sqlite3.connect((ROOT/"forward.sqlite3").as_uri()+"?mode=ro",uri=True)) as db:
        for stage,raw in db.execute("SELECT stage,data FROM samples"):
            p=json.loads(raw)
            if p["kind"]=="retest":
                session=p["symbol"]+"/"+p["session"]
                if p["cut"]>current.get(session,{}).get("cut",-1):
                    current[session]=dict(cut=p["cut"],level=p["level"],risk=p["risk"],
                                          stage=stage,retesting="breakAt" in p,market=p["market"])
            for name in ("ALL",p["symbol"]):
                kinds=[p["kind"]]
                if p["kind"]=="retest" and p["market"] in PLAN["markets"]:
                    kinds.append("btc")
                for kind in kinds:
                    key="/".join([name,p["session"],kind])
                    counts[key][stage]+=1
                    if stage=="closed":
                        results[key].append(p["result"])
    return dict(history=history,current=current,forward={k:dict(counts=dict(c),score=score(results[k]))
                                        for k,c in counts.items()})
