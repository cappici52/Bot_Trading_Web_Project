"""Replay Phase 21 hourly setups from development-only sources."""
from contextlib import closing
import numpy as np
import pandas as pd

from .confirm19 import read
from .edge_study import metrics
from .replay21 import prepare,replay
from .research19 import EDGE,development,open_readonly,verify_cutoff,STYLES
from .timing21 import ROOT as PRIOR

ROOT = PRIOR.parent/"phase22"
HOUR = STYLES["D"].step
STEP = STYLES["C"].step


def inputs():
    verify_cutoff()
    with closing(open_readonly(EDGE/"history.sqlite3")) as db:
        market = development(db,"D")
        detail = development(db,"C")
    tables,lo,hi = prepare(market,detail,"D")
    detail = {s:b[(b.index>=lo)&(b.index<hi)] for s,b in detail.items()}
    index = next(iter(detail.values())).index
    if not all(b.index.equals(index) for b in detail.values()):
        raise ValueError("Misaligned detail candles")
    base = replay(tables,detail,"D","retest_run",lo,hi)
    group = read(PRIOR/"study.json")["groups"]["D"]
    previous = next(x for x in group["rows"] if x["rule"]=="retest_run")
    if ((lo,hi,len(base))!=(group["start"],group["end"],previous["n"])
            or not np.isclose(metrics(base,lo,hi)["net"],previous["net"],rtol=0,atol=1e-10)):
        raise ValueError("Reference replay changed")
    return market,detail,tables,lo,hi,base


def audit(t,detail):
    records = []
    for r in t.to_dict("records"):
        b = detail[r["symbol"]]
        price = b.loc[r["at"],"open"]
        # Exclude the exit candle's high because its order relative to exit is unknown.
        peak = b.high.loc[r["at"]:r["exit"]-1].max()
        mfe = max(0.,float(r["gross"]),float(peak/price-1))
        records.append(dict(**r,hours=(r["exit"]-r["at"])/HOUR,mfe=mfe,giveback=mfe-r["gross"]))
    x = pd.DataFrame(records)
    def summarize(g):
        return dict(n=len(g),win=float((g.net>0).mean()),mean=float(g.net.mean()),
                    giveback=float(g.giveback.mean()),hours=float(g.hours.mean()),mfe=float(g.mfe.mean()))
    return dict(total=summarize(x),assets={k:summarize(g) for k,g in x.groupby("symbol")},
                exits={k:summarize(g) for k,g in x.groupby("reason")},trades=records)
