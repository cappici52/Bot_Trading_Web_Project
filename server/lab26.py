import json
import numpy as np
from .panel26 import PROTOCOL as P, ROOT, DEV, NEW, DAY, METHODS, CUTS, download, read, atomic
from .ensemble26 import panel, training, fit, score, benchmark
from .audit26 import group, audit
from .runtime import execution_lock

REPORT = ROOT/"results.json"
COUNT = (CUTS[-1]-CUTS[0]+14*DAY-1)//(14*DAY)


def simulate(x,width):
    ix = (x.entry-CUTS[0])//(14*DAY)
    counts = x.groupby(ix).net.agg(["sum","size"]).reindex(range(COUNT),fill_value=0)
    basket = x.groupby("entry")[["net","trough"]].sum().sort_index()/width
    curve = (1+basket.net).cumprod()
    prior = curve.shift(fill_value=1.)
    dd = float((1-(1+basket.trough)*prior/prior.cummax()).max())
    block = np.log1p(basket.net).groupby((basket.index-CUTS[0])//(14*DAY)).sum().reindex(range(COUNT),fill_value=0)
    choices = np.random.default_rng(26).integers(COUNT,size=(P["draws"],COUNT))
    paths = np.expm1(block.to_numpy()[choices].sum(1))
    totals,n = counts.to_numpy()[choices].sum(1).T
    lower = None if not n.all() else float(np.quantile(totals/n,.025/len(METHODS)))
    return dict(dd=dd,total=float(curve.iloc[-1]-1),lower=lower,
                p5=float(np.quantile(paths,.05)),p95=float(np.quantile(paths,.95)),
                loss=float((paths<0).mean()))


def evaluate(data,method,width):
    x = data[data[method]].copy()
    x["net"] = (x.gross-P["normal"])*x["size"]
    x["trough"] = (x.worst-P["normal"])*x["size"]
    n = len(x)
    stats = simulate(x,width) if n else dict.fromkeys(["dd","total","lower","p5","p95","loss"])
    gain = float(x.net.clip(lower=0).sum())
    loss = -float(x.net.clip(upper=0).sum())
    stress = float(((x.gross-P["stress"])*x["size"]).mean()) if n else None
    periods = group(x,"fold")
    checks = dict(count=n>=P["count"],factor=gain>0 and gain>=P["pf"]*loss,
                  dd=n>0 and stats["dd"]<=P["dd"],profit=gain>loss,
                  stress=n>0 and stress>0,interval=stats["lower"] is not None and stats["lower"]>0,
                  periods=len(periods)==len(CUTS)-1 and all(i["net"]>0 for i in periods))
    return dict(name=method,n=n,pf=gain/loss if loss else None,net=float(x.net.mean()) if n else None,
                stress=stress,checks=checks,passed=all(checks.values()),periods=periods,
                regimes=group(x,"regime"),exits=group(x,"reason"),assets=group(x,"s"),**stats)


def promoted(result):
    keys = {"count","factor","dd","profit","stress","interval","periods"}
    if result.get("protocol")!=json.loads(json.dumps(P)):
        return []
    def passed(rows,m):
        hits = [r for r in rows if r["name"]==m]
        return (len(hits)==1 and hits[0]["passed"] and set(hits[0]["checks"])==keys
                and all(hits[0]["checks"].values()))
    return [m for m in METHODS if all(passed(result[k],m) for k in ("dev","held"))]


def run():
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        if REPORT.exists():
            return read(REPORT)
        if not (ROOT/"audit.json").exists():
            from .history25 import fetch
            fetch()
            audit()
        download()
        train,coverage = panel(DEV)
        device = benchmark(training(train,CUTS[-2]))
        folds = {t:fit(training(train,t),device["selected"]) for t in CUTS[:-1]}
        dev = score(train,folds)
        result = dict(protocol=P,device=device,dev=[evaluate(dev,m,len(DEV)) for m in METHODS])
        # Keep the validation record before examining new symbols. No refits on held outcomes.
        atomic(ROOT/"development.json",result)
        unseen,new_coverage = panel(NEW)
        held = score(unseen,folds)
        result.update(held=[evaluate(held,m,len(NEW)) for m in METHODS],coverage=coverage|new_coverage)
        atomic(REPORT,result)
        return read(REPORT)


if __name__=="__main__":
    r = run()
    print(r["device"],promoted(r))
    for key in ("dev","held"):
        for row in r[key]:
            print(key,row["name"],row["n"],row["net"],row["total"],row["pf"],row["dd"],row["lower"])
