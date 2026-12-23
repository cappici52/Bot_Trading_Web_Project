"""Development-only audit of repeated proposals and immediate re-entry."""
from contextlib import closing
import pandas as pd
from .research19 import ROOT as PRIOR, ROLES, STYLES, open_readonly
from .hours19 import stats

ROOT = PRIOR.parent/"phase21"


def annotate(t,step):
    t = t.sort_values(["at","symbol"]).copy()
    new = t.groupby("symbol")["at"].diff().ne(step)
    t["age"] = t.groupby(["symbol",new.groupby(t.symbol).cumsum()]).cumcount()
    return t


def audit(t,step):
    t = annotate(t,step)
    baseline = t[t.baseline==1]
    immediate = baseline["at"]-baseline.groupby("symbol").exit.shift()==step
    return dict(proposals=len(t),repeated=int((t.age>0).sum()),late=stats(baseline[baseline.age>0]),
                fresh=stats(baseline[baseline.age==0]),immediate=stats(baseline[immediate]),
                other=stats(baseline[~immediate]))


def history():
    with closing(open_readonly(PRIOR/"development.sqlite3")) as db:
        return {r:audit(pd.read_sql_query(f'SELECT at,exit,symbol,baseline,net,stress FROM "{r}"',db),
                        STYLES[r].step) for r in ROLES}
