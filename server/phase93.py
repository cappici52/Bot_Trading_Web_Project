"""Read-only matched comparison of recorded plans. No execution or model selection."""
import asyncio
from collections import Counter
from contextlib import closing
import logging

from . import phase69, phase91
from .recovery91 import MINUTE, FEE, SLIP, next_open, replay, valid
from .meta_history import atomic, execution_lock

ROOT = phase91.ROOT.parent/"phase93"
REPORT = ROOT/"report.json"
METHODS = [(mode,target) for mode in ("zone","next") for target in (1,2,3,None)]


def compare(p,bars,at):
    t = next_open(p["created"])
    if t>=p["expires"]:
        return ("pending" if at<p["expires"] else "expired"), []
    if t+MINUTE>at:
        return "pending", []
    if not valid(bars.get(t)):
        return "gap", []
    opening = bars[t][0]
    # Next-open variant cannot chase a price beyond TP1 or buy below the stop.
    immediate = dict(p,zone=[opening,opening],entry=opening) if p["stop"]<opening<p["targets"][0] else None
    results = []
    for mode,target in METHODS:
        plan = p if mode=="zone" else immediate
        r = replay(plan,{},bars,at,fixed_target=target) if plan else dict(outcome="cancel")
        if r["outcome"] in ("pending","gap"):
            return r["outcome"], []
        if r["outcome"]!="closed":
            results.append(None)
            continue
        buy,sell = r["buy"]/(1+SLIP),r["sell"]/(1-SLIP)
        cost = r["buy"]*(1+FEE)
        units = min(p["units"],p["investment"]/cost,p["risk"]/(cost-p["stop"]*(1-SLIP)*(1-FEE)))
        gross = (sell-buy)*units
        net = (r["sell"]*(1-FEE)-cost)*units
        stress = (sell*(1-2*SLIP)*(1-2*FEE)-buy*(1+2*SLIP)*(1+2*FEE))*units
        results.append(dict(net=net,gross=gross,stress=stress,rate=net/(units*cost),
                            ambiguous=bool(r.get("ambiguous"))))
    return "matched",results


def stats(sample):
    trades = [x for x in sample if x]
    n = len(trades)
    gain = sum(max(x["net"],0) for x in trades)
    loss = sum(max(-x["net"],0) for x in trades)
    net = gain-loss
    gross = sum(x["gross"] for x in trades)
    return dict(plans=len(sample),closed=n,wins=sum(x["net"]>0 for x in trades),
                ambiguous=sum(x["ambiguous"] for x in trades),gross=gross,cost=gross-net,
                net=net,stress=sum(x["stress"] for x in trades),pf=gain/loss if loss else None,
                mean=sum(x["rate"] for x in trades)/n if n else None)


def audit(at,rows,bars):
    groups = {}
    for action in ("WAIT_CONFIRM","HOLD"):
        counts = Counter()
        samples = []
        for row in rows:
            p = row["plan"]
            if p["action"]!=action:
                continue
            outcome,results = compare(p,bars.get(row["symbol"],{}),at)
            counts[outcome] += 1
            if results:
                score = p["score"]
                band = "<70" if score<70 else "70–79" if score<80 else "80–89" if score<90 else "90–100"
                samples.append(([band,p["state"],row["symbol"],p["style"]],results))
        methods = []
        for i,(mode,target) in enumerate(METHODS):
            cuts = {}
            for j,key in enumerate(("score","regime","symbol","style")):
                cuts[key] = {v:stats([r[i] for tags,r in samples if tags[j]==v])
                             for v in sorted({tags[j] for tags,_ in samples})}
            methods.append(dict(mode=mode,target=target,summary=stats([r[i] for _,r in samples]),cuts=cuts))
        groups[action] = dict(total=sum(counts.values()),counts=dict(counts),methods=methods)
    return dict(at=at,start=min((r["plan"]["created"] for r in rows),default=None),groups=groups)


def run():
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"audit"):
        at,rows,bars = phase69.snapshot()
        if rows and phase91.CACHE.is_file():
            with closing(phase69.open_readonly(phase91.CACHE)) as db:
                for s,t,o,h,l,c in db.execute("SELECT symbol,t,o,h,l,c FROM bars WHERE step=? AND t+?<=?",
                                              (MINUTE,MINUTE,at)):
                    if s in bars:
                        bars[s].setdefault(t,(o,h,l,c))
        report = audit(at,rows,bars)
        atomic(REPORT,report)
        return report


async def monitor():
    while True:
        try:
            await asyncio.to_thread(run)
        except Exception:
            logging.exception("Phase 93 comparison unavailable")
        await asyncio.sleep(1800)


if __name__=="__main__":
    result = run()
    for folder in ("public","dist"):
        path = phase91.WEB/folder
        if path.is_dir():
            atomic(path/"study93.json",result)
    for k,g in result["groups"].items():
        print(k,g["counts"])
        for m in g["methods"]:
            s = m["summary"]
            print(m["mode"],m["target"],s["closed"],s["wins"],round(s["net"],2),round(s["stress"],2))
