"""Matched per-opportunity outcomes and simultaneous lower bounds for regime filters."""
import json
import numpy as np
from .archive64 import ROOT, RAW, ID, PANELS, FILTERS, window, register, execution_lock
from .exits63 import DAY
from .filters64 import panel
from .meta_history import atomic

FILE = ROOT/"report.json"


def bootstrap(dates, days):
    counts = np.bincount(dates,minlength=days)
    starts = np.random.default_rng(64).integers(days,size=(10000,(days+6)//7))
    idx = ((starts[:,:,None]+np.arange(7))%days).reshape(10000,-1)[:,:days]
    total = counts[idx].sum(1)

    def lower(x):
        if not total.all():
            return None
        daily = np.bincount(dates,weights=x,minlength=days)
        return float(np.quantile(daily[idx].sum(1)/total,.05/16))
    return lower


def stats(rows,k):
    selected = [r for r in rows if r["accept"][k]]
    n = len(selected)
    gain = sum(r["normal"] for r in selected)
    stress = sum(r["stress"] for r in selected)
    return dict(n=n,opportunities=len(rows),dates=len({r["t"]//DAY for r in selected}),
                wins=sum(r["normal"]>0 for r in selected),trade=gain/n if n else None,
                net=gain/len(rows) if rows else None,stress=stress/len(rows) if rows else None)


def evaluate(key,rows,coverage):
    start,end,assets,_ = window(key)
    days = (end-start)//DAY
    dates = np.array([(r["t"]-start)//DAY for r in rows])
    lower = bootstrap(dates,days)
    base = np.array([r["stress"] for r in rows])
    scores = {}
    for k in ("all",*FILTERS):
        s = stats(rows,k)
        mask = np.array([r["accept"][k] for r in rows])
        stress = np.where(mask,base,0.)
        halves = [stats([r for r,accept in zip(rows,part) if accept],k)["net"]
                  for part in (dates<days/2,dates>=days/2)]
        cash,edge = lower(stress),lower(stress-base)
        gates = dict(count=s["n"]>=50,dates=s["dates"]>=20,
                     halves=all(x is not None and x>0 for x in halves),
                     cash=cash is not None and cash>0,edge=edge is not None and edge>0)
        s.update(halves=halves,cash=cash,edge=edge,delta=float((stress-base).mean()),
                 failed=[name for name,ok in gates.items() if not ok] if k!="all" else [])
        scores[k] = s

    def breakdown(field,names):
        return {name:{k:stats([r for r in rows if r[field]==name],k) for k in scores} for name in names}
    return dict(scores=scores,assets=breakdown("symbol",assets),states=breakdown("state",("up","flat","down")),
                coverage=coverage)


def passed(panels):
    return [k for k in FILTERS if all(not panels[p]["scores"][k]["failed"] for p in PANELS)]


def report():
    x = json.loads(FILE.read_text(encoding="utf8"))
    if (ROOT/"protocol.json").read_text(encoding="utf8")!=RAW or x["id"]!=ID:
        raise ValueError("Protocol mismatch")
    if passed(x["panels"])!=x["passed"]:
        raise ValueError("Invalid comparison")
    return x


def run():
    register()
    with execution_lock(ROOT/"study"):
        if not FILE.exists():
            data = {key:evaluate(key,*panel(key)) for key in PANELS}
            atomic(FILE,dict(id=ID,panels=data,passed=passed(data)))
        return report()


if __name__=="__main__":
    result = run()
    public = ROOT.parents[1]/"web"/"public"
    public.mkdir(exist_ok=True)
    atomic(public/"filters64.json",result)
    print("Passed",result["passed"])
    for key,p in result["panels"].items():
        print(key,p["coverage"])
        for k,r in p["scores"].items():
            print(k,r["n"],r["dates"],r["wins"],*(round(r[v]*100,4) if r[v] is not None else None
                  for v in ("trade","net","stress","cash","edge")),r["failed"])
