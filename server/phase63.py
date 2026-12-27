"""Paired exit selection and one-shot historical validation. No order interface."""
import json
import numpy as np

from .archive63 import ROOT, RAW, ID, RULES, SPLIT, END, register, execution_lock
from .exits63 import panel, DAY
from .meta_history import atomic

FILE = ROOT/"report.json"


def values(rows, key, field):
    return np.array([r["scores"][key][field] for r in rows], dtype=float)


def choose(rows):
    return max(RULES,key=lambda k:float(values(rows,k,"stress").mean()))


def stats(rows, key):
    x = values(rows,key,"normal")
    return dict(n=len(rows),dates=len({r["t"]//DAY for r in rows}),wins=int((x>0).sum()),
                mean=float(x.mean()) if rows else None,
                stress=float(values(rows,key,"stress").mean()) if rows else None,
                reasons={reason:sum(r["scores"][key]["reason"]==reason for r in rows)
                         for reason in ("target","stop","timeout")})


def overview(rows):
    def compare(group):
        return {k:stats(group,k) for k in RULES}
    return dict(all=compare(rows),states={state:compare([r for r in rows if r["state"]==state])
                for state in ("up","flat","down")},
                assets={s:compare([r for r in rows if r["symbol"]==s])
                        for s in sorted({r["symbol"] for r in rows})})


def evidence(rows, key):
    # Sample whole calendar blocks jointly, including quiet dates and simultaneous entries.
    days = (END-SPLIT)//DAY
    dates = np.array([(r["t"]-SPLIT)//DAY for r in rows])
    counts = np.bincount(dates,minlength=days)
    starts = np.random.default_rng(63).integers(days,size=(10000,(days+6)//7))
    idx = ((starts[:,:,None]+np.arange(7))%days).reshape(len(starts),-1)[:,:days]
    total = counts[idx].sum(1)

    def lower(x):
        if not total.all():
            return None
        daily = np.bincount(dates,weights=x,minlength=days)
        return float(np.quantile(daily[idx].sum(1)/total,.05/2))

    stressed = values(rows,key,"stress")
    cash = lower(stressed)
    edge = lower(stressed-values(rows,"mean1","stress"))
    first = dates<days/2
    normal = values(rows,key,"normal")
    halves = [float(normal[mask].mean()) if mask.any() else None for mask in (first,~first)]
    gates = dict(count=len(rows)>=50,dates=np.count_nonzero(counts)>=20,
                 halves=all(v is not None and v>0 for v in halves),
                 cash=cash is not None and cash>0,edge=edge is not None and edge>0)
    return dict(cash=cash,edge=edge,halves=halves,failed=[k for k,v in gates.items() if not v])


def report():
    data = json.loads(FILE.read_text(encoding="utf8"))
    if (ROOT/"protocol.json").read_text(encoding="utf8")!=RAW or data["id"]!=ID:
        raise ValueError("Protocol mismatch")
    if data["selected"]!=max(RULES,key=lambda k:data["dev"]["all"][k]["stress"]):
        raise ValueError("Selection mismatch")
    return data


def run():
    register()
    with execution_lock(ROOT/"study"):
        if not FILE.exists():
            dev = panel(False)
            key = choose(dev)
            held = panel(True)
            atomic(FILE,dict(id=ID,selected=key,dev=overview(dev),test=overview(held),
                             evidence=evidence(held,key)))
        return report()


if __name__=="__main__":
    result = run()
    # Serve the immutable aggregate without restarting active forward collectors.
    public = ROOT.parents[1]/"web"/"public"
    public.mkdir(exist_ok=True)
    atomic(public/"exits63.json",result)
    key = result["selected"]
    print(key,result["evidence"])
    for split in ("dev","test"):
        data = result[split]
        for k,row in data["all"].items():
            print(split,k,row["n"],row["dates"],row["wins"],round(row["mean"]*100,4),
                  round(row["stress"]*100,4),row["reasons"])
        for state,stats_by_rule in data["states"].items():
            print(state,stats_by_rule[key]["n"],stats_by_rule[key]["mean"])
