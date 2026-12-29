"""Independent Bangkok noon observation window, no retrospective fills."""
import asyncio
from collections import Counter, defaultdict
from contextlib import closing
import json
import sqlite3

from .live100 import Monitor, create
from .phase104 import ROOT, PLAN
from .phase103 import summarize
from .plans100 import DAY, M

NOON=300*M  # 05:00 UTC = 12:00 Bangkok


class Noon(Monitor):
    def __init__(self,original,db):
        super().__init__(original.engine,db)
        self.symbols=original.symbols
        self.eligible=original.eligible
        self.tick_size=original.tick_size

    def schedule(self,at):
        cut=at//DAY*DAY+NOON
        if cut<=at<cut+60*M:
            yield "1d",cut

    def generate(self,s,frame,cut,at):
        plans=create(self.engine.book,s,frame,cut-NOON,self.tick_size(s))
        return [dict(p,cut=cut,activation=at) for p in plans if p["key"]==s+"/1d/BREAKOUT"]

    def annotate(self,p,at):
        p.update(created=at,late=False)


def start(originals,stack,workers):
    ROOT.mkdir(exist_ok=True,parents=True)
    db=stack.enter_context(closing(sqlite3.connect(ROOT/"noon.sqlite3")))
    db.execute("PRAGMA journal_mode=WAL")
    observers=[Noon(w,db) for w in originals]
    for i,worker in enumerate(observers):
        workers.append(asyncio.create_task(worker.run(),name=f"noon104-{i}"))
    return observers


def report():
    history={}
    try:
        data=json.loads((ROOT/"report.json").read_text(encoding="utf8"))
        if data["plan"]==PLAN:
            history=data["symbols"]
    except (OSError,ValueError,KeyError,TypeError):
        pass
    counts=defaultdict(Counter)
    results=defaultdict(list)
    with closing(sqlite3.connect((ROOT/"noon.sqlite3").as_uri()+"?mode=ro",uri=True)) as db:
        for key,stage,raw in db.execute("SELECT k,stage,data FROM samples"):
            for name in ("ALL",key.split("/")[0]):
                counts[name][stage]+=1
                if stage=="closed":
                    results[name].append(json.loads(raw)["result"])
    return dict(history=history,noon={s:dict(counts=dict(c),score=summarize(results[s]))
                                    for s,c in counts.items()})
