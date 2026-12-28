"""Paired comparison on historical entries, separate from all live portfolios."""
import json
import numpy as np

from . import archive88, phase87
from .archive88 import ROOT, PLAN, SYMBOLS, RULES, WINDOWS, read, load
from .exits88 import replay
from .meta_history import atomic, execution_lock
from .replay86 import DAY, STYLES, summarize


def check_prior(panel,prior):
    expected = [(r["t"],r["outcomes"]["cost"]["result"]) for r in prior["records"]
                if r["outcomes"]["cost"]["state"]=="closed"]
    actual = [(e["plan"]["created"],e["result"]) for e in panel["entries"] if e["result"]]
    if actual!=expected or panel["slots"]!=len(prior["records"]):
        raise ValueError("Phase 87 entry mismatch")


def bound(daily):
    n = len(daily)
    ix = np.random.default_rng(88).integers(n,size=(20000,(n+29)//30))
    widths = np.minimum(30,n-30*np.arange(ix.shape[1]))
    sums = np.r_[0.,np.tile(daily,2).cumsum()]
    return float(np.quantile((sums[ix+widths]-sums[ix]).sum(axis=1),.05/12))


def compare(rows,start,end,primary=False):
    matched = [r for r in rows if all(r["outcomes"][k] is not None for k in RULES)]
    scores = {}
    days = (end-start)//DAY
    for k in RULES:
        results = [r["outcomes"][k] for r in matched]
        score = summarize(results)
        score["wins"] = sum(x["net"]>1e-8 for x in results)
        score["legs"] = sum(x["legs"] for x in results)
        daily = np.zeros((2,days))
        for r,x in zip(matched,results):
            daily[:,(r["at"]-start)//DAY] += (x["net"],x["stress"])
        score["halves"] = [part.sum(axis=1).tolist() for part in np.split(daily,[days//2],axis=1)]
        if primary:
            if k=="base":
                reference = daily[1]
            score["cashBound"] = bound(daily[1])
            score["baseBound"] = bound(daily[1]-reference)
        scores[k] = score
    return dict(total=len(rows),excluded=len(rows)-len(matched),scores=scores)


def evaluate(key,frames,prior=None):
    rows = []
    for s in SYMBOLS:
        panel = read(s,key)
        if prior is not None:
            check_prior(panel,prior[s][key])
        rows.extend(dict(**r,symbol=s) for r in replay(panel,frames[s]))
    start,end = panel["start"],panel["end"]
    groups = {"all":compare(rows,start,end,key=="extra")}
    for k in (*SYMBOLS,*STYLES):
        groups[k] = compare([r for r in rows if k in (r["symbol"],r["style"])],start,end)
    return dict(start=start,end=end,groups=groups)


def select(periods):
    return max(RULES[1:],key=lambda k:min(periods[w]["groups"]["all"]["scores"][k]["stress"]
                                           for w in WINDOWS))


def passes(score):
    return (score["n"]>=100 and score["cashBound"]>0 and score["baseBound"]>0
            and all(min(pair)>0 for pair in score["halves"]))


def run():
    archive88.register()
    with execution_lock(ROOT/"study"):
        prior = json.loads((phase87.ROOT/"records.json").read_text(encoding="utf8"))
        if prior["plan"]!=phase87.PLAN:
            raise ValueError("Unknown Phase 87 inputs")
        frames = {s:load(s) for s in SYMBOLS}
        periods = {k:evaluate(k,frames,prior["panels"]) for k in WINDOWS}
        choice = select(periods)
        lock = ROOT/"selection.json"
        dev = dict(periods=periods,choice=choice,plan=PLAN)
        if not lock.exists():
            atomic(lock,dev)
        if json.loads(lock.read_text(encoding="utf8"))!=dev:
            raise ValueError("Selection changed")
        periods["extra"] = evaluate("extra",frames)
        score = periods["extra"]["groups"]["all"]["scores"][choice]
        report = dict(plan=PLAN,choice=choice,periods=periods,passed=passes(score))
        atomic(ROOT/"report.json",report)
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study88.json",report)
        return report


if __name__=="__main__":
    data = run()
    print(data["choice"],data["passed"])
    for key,p in data["periods"].items():
        g = p["groups"]["all"]
        print(key,g["total"],g["excluded"])
        for k,v in g["scores"].items():
            print(k,v["wins"],v["n"],round(v["net"],2),round(v["stress"],2))
