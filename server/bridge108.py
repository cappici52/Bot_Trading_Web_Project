"""Reconcile Phase 107 with the expanded development sample, without reading final assets."""
import json

import numpy as np

from .meta_history import atomic
from .archive102 import TICKS as ORIGINAL
from .paths107 import ROOT as OLD
from .phase107 import correlations, simulate
from .phase108 import PUBLIC, DEV, RISK, BEGIN, END, CAPITAL, evaluate, load, subset


def compare():
    with np.load(OLD/"paths.npz",allow_pickle=False) as archive:
        meta=json.loads(str(archive["meta"]))
        original=[dict(t,marks=archive[str(i)]) for i,t in enumerate(meta["trades"])]
    ref=simulate(original,correlations(meta["daily"]),RISK,True)
    output=[dict(n=ref["counts"]["taken"],net=ref["profit"]/CAPITAL,dd=ref["drawdown"])]
    print("107 original 20",ref["counts"]["taken"],ref["profit"]/CAPITAL,ref["drawdown"])
    earliest=min(t["start"] for t in original)
    rows,corr,_=load(DEV)
    for label,coins,start in [("20 since first 107 entry",ORIGINAL,earliest),
                              ("20 extended",ORIGINAL,BEGIN),("additional 20",set(DEV)-set(ORIGINAL),BEGIN),
                              ("all 40",DEV,BEGIN)]:
        trades=[t for t in subset(rows,"btc",start,END) if t["symbol"] in coins]
        stats,_=evaluate(trades,corr,start//86400000*86400000,END)
        output.append(stats)
        print(label,stats["n"],stats["net"],stats["dd"],stats["annual"])


    if PUBLIC.exists():
        data=json.loads(PUBLIC.read_text())
        data["bridge"]=output
        atomic(PUBLIC,data)


if __name__=="__main__":
    compare()
