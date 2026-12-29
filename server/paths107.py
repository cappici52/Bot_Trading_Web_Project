"""Recreate the frozen Retest+BTC cohort with private per-minute valuation paths."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np
from . import phase104, phase105
from .archive102 import TICKS
from .edge_history import verify_cutoff
from .meta_history import atomic, execution_lock
from .phase101 import load, regimes

ROOT=phase105.ROOT.parent/"phase107"
PLAN=dict(version=1,source=phase105.PLAN,capital=10000,risks=[.0025,.005,.01],
          allocation=.25,total=.03,cluster=.015,correlation=.7,days=60,minOrder=10)


def extract(s):
    return phase104.replay(s,paired=True,portfolio=True)


def run():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"extract"):
        prior=json.loads((phase105.ROOT/"report.json").read_text())
        if prior["plan"]!=PLAN["source"]:
            raise ValueError("Phase 105 rules changed")
        protocol=ROOT/"protocol.json"
        if protocol.exists() and json.loads(protocol.read_text())!=PLAN:
            raise ValueError("Phase 107 protocol changed")
        atomic(protocol,PLAN)
        market=regimes(load("BTCUSDT"))
        trades=[]
        daily={}
        paths={}
        with ProcessPoolExecutor(2,initializer=phase104.init,initargs=(market,)) as pool:
            for s,rows,closes in pool.map(extract,TICKS):
                reference=prior["symbols"][s]["btc"]
                if any(v!=reference[k] for k,v in phase105.score(rows).items()):
                    raise ValueError("Replay mismatch "+s)
                daily[s]={str(i):v for i,v in closes.items()}
                for row in rows:
                    paths[str(len(trades))]=row.pop("marks")
                    trades.append(row)
                print(s,len(rows),flush=True)
        tmp=ROOT/"paths.tmp.npz"
        np.savez_compressed(tmp,**paths,meta=json.dumps(dict(plan=PLAN,trades=trades,daily=daily),allow_nan=False))
        tmp.replace(ROOT/"paths.npz")


if __name__=="__main__":
    run()
