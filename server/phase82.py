"""Audit Phase 81 trading costs with identical entries, exits and sleeve weights."""
import json
import math

from . import archive61, archive81, phase79, phase81
from .exits73 import CAPITAL, FEE, SLIP, simulate
from .meta_history import atomic
from .runtime import execution_lock

ROOT = archive81.ROOT.parent/"phase82"
PLAN = dict(version=1,prior=archive81.PLAN,fee=FEE,slip=SLIP,scales=[0,.5,1,1.5],
            method="Attribute realized quantities, separately replay proportional costs with compounding. "
                   "No signal reselection. Losses before costs use reference entry and sale.")


def check(actual,expected):
    if not math.isclose(actual,expected,rel_tol=1e-9,abs_tol=1e-7):
        raise ValueError("Phase 81 reconciliation failed")


def attribution(row,size):
    entry,sale = row["entry"],row["sale"]
    qty = row["budget"]/size/((1+FEE)*(1+SLIP)*entry)
    gross = qty*(sale-entry)
    fee = qty*FEE*(entry*(1+SLIP)+sale*(1-SLIP))
    slip = qty*SLIP*(entry+sale)
    net = row["pnl"]/size
    check(fee+slip,row["cost"]/size)
    check(gross-fee-slip,net)
    return dict(t=row["t"],symbol=row["symbol"],gross=gross,fee=fee,slip=slip,net=net,
                flipped=gross>0 and net<=0)


def totals(rows):
    result = {k:math.fsum(r[k] for r in rows) for k in ("gross","fee","slip","net")}
    return dict(**result,n=len(rows),grossWins=sum(r["gross"]>0 for r in rows),
                wins=sum(r["net"]>0 for r in rows),flipped=sum(r["flipped"] for r in rows))


def audit_asset(symbol,frame,btc,start,end,source,size,prior):
    trades,picks,rows,base,_ = phase81.opportunities(symbol,frame,btc,start,end,source)
    output = {}
    for key in phase81.METHODS:
        kept,chosen = phase81.choices(rows,picks,key)
        normal = base if key=="original" else simulate(trades,key,start,end,decisions=chosen)
        results = [attribution(r,size) for r in normal["history"]]
        stats = totals(results)
        check(stats["net"],prior[key]["net"]*CAPITAL/size)
        check(len(kept),prior[key]["n"])
        check(stats["n"],len(kept))
        fills = [(r["t"],r["exit"],r["entry"],r["sale"]) for r in normal["history"]]
        scenarios = []
        for scale in PLAN["scales"]:
            run = normal if scale==1 else simulate(trades,key,start,end,scale,decisions=chosen)
            if fills!=[(r["t"],r["exit"],r["entry"],r["sale"]) for r in run["history"]]:
                raise ValueError("Cost change altered execution times or prices")
            scenarios.append(run["net"]*CAPITAL/size)
        output[key] = dict(**stats,scenarios=scenarios,rows=results)
    return output


def aggregate(parts,key,prior):
    assets = {s:v[key] for s,v in parts.items()}
    rows = sorted((r for a in assets.values() for r in a["rows"]),key=lambda r:(r["t"],r["symbol"]))
    summary = totals(rows)
    scenarios = [math.fsum(a["scenarios"][i] for a in assets.values()) for i in range(4)]
    check(summary["n"],prior["n"])
    check(summary["fee"]+summary["slip"],prior["cost"])
    check(summary["net"],prior["net"]*CAPITAL)
    check(scenarios[2],summary["net"])
    check(scenarios[3],prior["stress"]*CAPITAL)
    return dict(**summary,scenarios=scenarios,assets=assets)


def study(groups):
    prior = json.loads((archive81.ROOT/"report.json").read_text(encoding="utf8"))
    if prior["plan"]!=archive81.PLAN or prior["groups"]!=groups:
        raise ValueError("Phase 81 membership changed")
    source = phase81.source_models(json.loads((phase79.ROOT/"report.json").read_text(encoding="utf8")))
    btc = archive61.load("BTCUSDT")
    panels = {}
    for key,group in groups.items():
        window = prior["panels"][key]
        refs = {a["symbol"]:a["scores"] for a in window["assets"]}
        parts = {s:audit_asset(s,archive81.load(key,s),btc,window["start"],window["end"],
                               source,len(group),refs[s]) for s,_ in group}
        panels[key] = {m:aggregate(parts,m,window["scores"][m]) for m in phase81.METHODS}
    return dict(plan=PLAN,groups=groups,panels=panels)


def run():
    groups = archive81.register()
    ROOT.mkdir(parents=True,exist_ok=True)
    with execution_lock(ROOT/"study"):
        path = ROOT/"report.json"
        if not path.exists():
            atomic(path,study(groups))
        data = json.loads(path.read_text(encoding="utf8"))
        if data["plan"]!=PLAN or data["groups"]!=groups:
            raise ValueError("Phase 82 report mismatch")
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study82.json",data)
        return data


if __name__=="__main__":
    for window,methods in run()["panels"].items():
        for key,row in methods.items():
            print(window,key,row["n"],row["grossWins"],row["flipped"],
                  *(round(row[k],2) for k in ("gross","fee","slip","net")),
                  [round(v,2) for v in row["scenarios"]])
