"""Historical timing diagnostics. Neither the observed path nor the alternatives feed orders."""
import json
import math

import numpy as np

from . import archive61, archive73, archive74, archive75, archive76, phase75, phase76
from .exits73 import MINUTE, TERM, exit_fill, simulate, prepare
from .frames75 import policy
from .patterns71 import net
from .meta_history import atomic, execution_lock

ROOT = archive76.ROOT.parent/"phase77"
STAGES = ("original", "macro")


def inspect_path(path, rule):
    """Only pre-exit bars and the actual fill are observable during the position."""
    if rule not in ("hold", "stop5") or len(path)!=TERM//MINUTE+1:
        raise ValueError("Expected a complete seven-day path and Phase 74 exit")
    entry = float(path[0,0])
    i, sale, why = exit_fill(path, rule, 0)
    # The stop minute's high/low order is unknowable. Include its open and fill only.
    peak = max(entry, sale, float(path[i,0]), float(path[:i,1].max(initial=entry)))
    trough = min(entry, sale, float(path[i,0]), float(path[:i,2].min(initial=entry)))
    marks = net(path[:i,3]/entry-1)
    best = float(marks.max()) if i else None
    result = net(sale/entry-1)

    def alternative(bars):
        _, price, _ = exit_fill(bars,rule,0)
        return float(net(price/bars[0,0]-1)-result)

    return dict(minutes=i,why=why,entry=entry,sale=sale,net=result,
                mfe=peak/entry-1,mae=trough/entry-1,best=best,
                greenLoss=result<0 and best is not None and best>0,
                delay=alternative(path[60:]),early=alternative(path[:1441]),
                day7=float(net(path[-1,0]/entry-1)))


def audit(frames, prior):
    start,end = prior["start"],prior["end"]
    trades = prepare(frames,start,end)
    refs = {(r["t"],r["symbol"]):r for r in prior["rows"]}
    if set(refs)!={(t,s) for t,s,_,_ in trades}:
        raise ValueError("Signal dates changed")
    ledgers = {}
    for stage in STAGES:
        picks = {k:policy(r,stage) for k,r in refs.items()}
        replay = simulate(trades,stage,start,end,decisions=picks)
        expected = prior["scores"][stage]
        if len(replay["history"])!=expected["n"] or not np.allclose(
                replay["curve"],expected["curve"],rtol=0,atol=1e-7):
            raise ValueError("Historical ledger changed")
        ledgers[stage] = {(r["t"],r["symbol"]):r for r in replay["history"]}
    rows = []
    for t,s,path,_ in trades:
        original = ledgers["original"].get((t,s))
        if original is None:
            continue
        macro = ledgers["macro"].get((t,s))
        data = inspect_path(path,policy(refs[t,s],"original")[1])
        if (not math.isclose(original["net"],data["net"],abs_tol=1e-12)
                or original["exit"]!=t+data["minutes"]*MINUTE
                or not math.isclose(original["pnl"],refs[t,s]["prior"],abs_tol=1e-8)):
            raise ValueError("Trade reconciliation failed")
        rows.append(dict(t=t,symbol=s,original=original["pnl"],
                         macro=macro["pnl"] if macro else None,**data))
    return rows


def run():
    archive75.register()
    archive76.register()
    ROOT.mkdir(parents=True,exist_ok=True)
    with execution_lock(ROOT/"study"):
        sources = phase75.run()["panels"]
        saved = json.loads(phase76.FILE.read_text(encoding="utf8"))
        if saved["plan"]!=archive76.PLAN:
            raise ValueError("Unexpected Phase 76 protocol")
        def load(source,*args):
            return {s:source.load(*args,s) for s in archive61.SYMBOLS}
        panels = {"repeat":audit(load(archive76),saved["panels"]["repeat"])}
        frames = load(archive61)
        for key in ("dev","test"):
            panels[key] = audit(frames,sources[key])
        del frames
        for source in (archive73,archive74,archive75):
            for key in source.WINDOWS:
                panels[key] = audit(load(source,key),sources[key])
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study77.json",dict(panels=panels))
        return panels


if __name__=="__main__":
    for key,rows in run().items():
        print(key,len(rows),sum(r["macro"] is not None for r in rows))
