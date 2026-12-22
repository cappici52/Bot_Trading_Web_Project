"""Cost-aware entry replay, confined to the development archive."""
from contextlib import closing
import numpy as np
import pandas as pd

from .audit20 import ROOT, DEVELOPMENT, ROLES, STYLES, open_readonly, reconcile
from .forecast20 import split, forecast
from .hours19 import stats
from .meta_events import take
from .meta_history import atomic
from .scenarios20 import scenarios
from .runtime import execution_lock


def select(events,p):
    allowed = np.isfinite(p["stress"])&(p["stress"]>0)
    return take(events,allowed)


def evaluate(events,style):
    baseline = take(events)
    start,end = int(events["at"].min()),int(events["at"].max())
    edges = [start+(end-start)*i//10 for i in (4,6,8,10)]
    out = []
    for lo,hi in zip(edges,edges[1:]):
        model,v = split(events,style,lo)
        v = v[v["at"]<hi-(style.bars+1)*style.step]
        if v.empty:
            continue
        p = forecast(v,model)
        out.append(v.assign(expected=p["net"],guard=p["stress"]))
    validation = pd.concat(out,ignore_index=True)
    chosen = select(validation,dict(stress=validation.guard.to_numpy()))
    before = take(validation)
    return dict(audit=reconcile(baseline,style.settings()),scenarios=scenarios(baseline),
                before=stats(before),chosen=stats(chosen),folds=len(out),
                expected=float(chosen.expected.mean()) if len(chosen) else None,
                signals=len(validation),skipped=int((validation.guard<=0).sum()))


def build(root=ROOT):
    with execution_lock(root/"build"),closing(open_readonly(DEVELOPMENT/"development.sqlite3")) as db:
        result = {}
        for r in ROLES:
            t = pd.read_sql_query(f'SELECT * FROM "{r}" ORDER BY at,symbol',db)
            result[r] = evaluate(t,STYLES[r])
            print(r,result[r]["before"],result[r]["chosen"],flush=True)
        atomic(root/"study.json",result)


if __name__=="__main__":
    build()
