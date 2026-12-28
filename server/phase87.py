"""Offline comparison only. The archived journal never supplies execution quotes."""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import phase86
from .archive61 import SYMBOLS, verify_cutoff
from .entries87 import WINDOWS, RULES, run_symbol
from .meta_history import atomic, execution_lock
from .replay86 import DAY, STYLES, summarize

ROOT = phase86.ROOT.parent/"phase87"
PLAN = dict(version=1,prior=phase86.PLAN,rules=list(RULES),
            schedule="Phase86 creation slots only. Independent hypothetical plans may overlap.",
            entries="Original zone, 0.35-0.50 ATR dip, red then green above prior high (1m), "
                    "1h and 4h alignment, closed 5m breakout then resistance to +0.15 ATR "
                    "below TP1 with net TP2 RR >=1.25, or stressed TP2 RR >=1.5.",
            size="Frozen stops, targets, units and trail. Reduce units on higher entries to "
                 "cap original investment and loss at stop.",
            compare="Drop unresolved slots across all rules. No fill scores zero. "
                    "At least 100 closes, positive stressed result and positive paired "
                    "30-day circular lower bounds vs base and zero in both windows, "
                    "20000 draws, tail .05/20. Previously studied dates, no promotion.")


def validate(data,prior):
    if (data["plan"]!=PLAN or prior["plan"]!=phase86.PLAN
            or set(data["panels"])!=set(SYMBOLS)):
        raise ValueError("Protocol mismatch")
    for s in SYMBOLS:
        for key in WINDOWS:
            panel = data["panels"][s][key]
            old = prior["panels"][s][key]
            if (panel["base"]!=old["results"]["all"] or panel["start"]!=old["start"]
                    or panel["end"]!=old["end"] or
                    len(panel["records"])!=old["scans"]-old["counts"].get("busy",0)
                    -old["counts"].get("blocked",0)):
                raise ValueError("Phase 86 replay mismatch")


def experiment():
    verify_cutoff()
    prior = json.loads((phase86.ROOT/"historical.json").read_text(encoding="utf8"))
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"experiment"):
        protocol = ROOT/"protocol.json"
        if not protocol.exists():
            atomic(protocol,PLAN)
        if json.loads(protocol.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Protocol changed")
        path = ROOT/"records.json"
        if not path.exists():
            with ProcessPoolExecutor(max_workers=3) as pool:
                panels = dict(zip(SYMBOLS,pool.map(run_symbol,SYMBOLS),strict=True))
            data = dict(plan=PLAN,panels=panels)
            validate(data,prior)
            atomic(path,data)
        data = json.loads(path.read_text(encoding="utf8"))
        validate(data,prior)
        return data["panels"]


def lower(values):
    """Lower bound for summed paired USDT, clustered by UTC creation day."""
    days = len(values)
    starts = np.random.default_rng(87).integers(days,size=(20000,(days+29)//30))
    widths = np.minimum(30,days-30*np.arange(starts.shape[1]))
    rolling = np.r_[0.,np.tile(values,2).cumsum()]
    return float(np.quantile((rolling[starts+widths]-rolling[starts]).sum(axis=1),.05/20))


def compare(records,start,end,primary=False):
    rows = [r for r in records if all(r["outcomes"][k]["state"]!="pending" for k in RULES)]
    scores = {}
    baseline = [r["outcomes"]["base"]["result"] for r in rows]
    for k in RULES:
        chosen = [r["outcomes"][k]["result"] for r in rows]
        score = summarize([v for v in chosen if v is not None])
        missed = [a["net"] for a,b in zip(baseline,chosen) if a and not b]
        score.update(missed=sum(v>0 for v in missed),avoided=sum(v<0 for v in missed),
                     missedProfit=sum(max(v,0) for v in missed),
                     avoidedLoss=-sum(min(v,0) for v in missed),
                     added=sum(1 for a,b in zip(baseline,chosen) if b and not a))
        if primary:
            daily = np.zeros((end-start)//DAY)
            for r,v in zip(rows,chosen):
                if v:
                    daily[(r["t"]-start)//DAY] += v["stress"]
            if k=="base":
                reference = daily
            score.update(cashBound=lower(daily),baseBound=lower(daily-reference))
        scores[k] = score
    return dict(total=len(records),excluded=len(records)-len(rows),scores=scores)


def run():
    panels = experiment()
    report = dict(plan=PLAN,periods={})
    for key in WINDOWS:
        data = panels[SYMBOLS[0]][key]
        start,end = data["start"],data["end"]
        records = [dict(**r,symbol=s) for s in SYMBOLS for r in panels[s][key]["records"]]
        groups = {"all":records}
        for k in (*SYMBOLS,*STYLES):
            groups[k] = [r for r in records if k in (r["symbol"],r["style"])]
        report["periods"][key] = {k:compare(v,start,end,k=="all") for k,v in groups.items()}
    report["passed"] = [k for k in RULES[1:] if all(
        row["n"]>=100 and min(row["stress"],row["cashBound"],row["baseBound"])>0
        for row in (p["all"]["scores"][k] for p in report["periods"].values()))]
    with execution_lock(ROOT/"publish"):
        atomic(ROOT/"report.json",report)
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study87.json",report)
    return report


if __name__=="__main__":
    result = run()
    print("Passed research checks",result["passed"])
    for year,groups in result["periods"].items():
        print(year,groups["all"]["total"],groups["all"]["excluded"])
        for k,r in groups["all"]["scores"].items():
            print(k,r["n"],r["wins"],round(r["net"],2),round(r["stress"],2),
                  r["missed"],r["avoided"],r["added"],round(r["baseBound"],2))
