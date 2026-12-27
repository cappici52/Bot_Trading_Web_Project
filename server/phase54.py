"""Local-only re-entry screening. Never alters the original studies."""
import json
from .phase53 import (ROOT as PRIOR, BTC, EXTRA, NAMES, observations, calendar,
                      execution_lock, verify_cutoff, atomic, report as previous)
from .filter54 import YEARS, MODELS, THRESHOLD, boundary, inputs, fit, examples, evaluate, tier

ROOT = PRIOR.parent/"phase54"
FILE = ROOT/"screen.json"


def tiers():
    result = []
    for p in previous()["panels"]:
        methods = p["methods"]
        for key in ("price","confirmed"):
            s = methods[key]
            result.append(dict(symbol=p["symbol"],method=key,closed=s["closed"],net=s["net"],
                               dd=s["dd"],stress=s["stress"],**tier(s,methods["base"])))
    return result


def report():
    data = json.loads(FILE.read_text())
    if (data["threshold"]!=THRESHOLD or data["tiers"]!=tiers() or
            list(data["results"])!=[s for s in NAMES if s not in EXTRA]):
        raise ValueError("Mismatched report")
    for methods in data["results"].values():
        for k in MODELS:
            expected = tier(methods[k],methods["price"])
            if any(methods[k][name]!=v for name,v in expected.items()):
                raise ValueError("Invalid ML tier")
    return data


def run():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        if FILE.exists():
            return report()
        ranks = tiers()
        references = {e:observations(BTC,e,features=inputs) for e in (False,True)}
        pool,panels = [],{}
        for symbol in NAMES:
            extra = symbol in EXTRA
            data = references[False] if symbol==BTC else observations(symbol,extra,features=inputs)
            times = list(calendar(symbol))
            rows = [data.get(t) if t in references[extra] else None for t in times]
            pool.extend(examples(rows,times))
            if not extra:
                start = next(i for i,t in enumerate(times) if t>=boundary(YEARS[0]))
                for t,row in zip(times,rows,strict=True):
                    if row:
                        row["at"] = t
                panels[symbol] = rows[start:],times[start:]
        folds,models = [],{}
        for year in YEARS:
            n,models[year] = fit(pool,boundary(year))
            folds.append(dict(year=year,n=n))
        results = {s:evaluate(rows,times,models) for s,(rows,times) in panels.items()}
        atomic(FILE,dict(threshold=THRESHOLD,tiers=ranks,folds=folds,results=results))
        return report()


if __name__=="__main__":
    print(run()["folds"])
