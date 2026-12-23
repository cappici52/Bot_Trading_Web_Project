"""Fixed development comparison only. No retuning or protected outcomes."""
from contextlib import closing

from .edge_study import metrics,blockers,TRIALS
from .meta_history import atomic
from .passive21 import passive
from .replay21 import prepare,replay,RULES,DETAIL
from .research19 import EDGE,development,open_readonly,verify_cutoff,execution_lock,ROLES,STYLES
from .timing21 import ROOT,history


def score(trades,lo,hi):
    result = metrics(trades,lo,hi,detail=True)
    # Discard trades crossing time boundaries in the consistency check.
    edges = [lo+(hi-lo)*i//3 for i in range(4)]
    folds = []
    for a,b in zip(edges,edges[1:]):
        part = trades[(trades["at"]>=a)&(trades.exit<b)]
        folds.append(metrics(part,a,b)["stress"])
    valid = sum(v>0 for v in folds)>=2
    return dict(**result,folds=folds,blocked=blockers(dict(valid=valid),result))


def run(root=ROOT):
    verify_cutoff()
    with execution_lock(root/"research"),closing(open_readonly(EDGE/"history.sqlite3")) as db:
        timing = history()
        groups = {}
        previous = None
        for r in ROLES:
            markets = development(db,r)
            lower = previous or markets
            tables,lo,hi = prepare(markets,lower,r)
            bench = passive(markets,lo,hi,STYLES[r].step)
            rows = []
            for rule in RULES:
                fine = replay(tables,lower,r,rule,lo,hi)
                m = score(fine,lo,hi)
                native = metrics(replay(tables,markets,r,rule,lo,hi,False),lo,hi) if r!="A" else m
                rows.append(dict(rule=rule,native=native["net"],**m))
            groups[r] = dict(start=lo,end=hi,interval=STYLES[r].interval,detail=STYLES[DETAIL[r]].interval,
                             benchmark=bench,timing=timing[r],rows=rows)
            print(r,[(v["rule"],v["n"],round(v["net"]*100,2)) for v in rows],flush=True)
            previous = markets
        atomic(root/"study.json",dict(groups=groups,trials=len(ROLES)*len(RULES),correction=TRIALS))


if __name__=="__main__":
    run()
