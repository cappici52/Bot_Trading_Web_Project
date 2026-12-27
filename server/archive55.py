"""Fixed cross-asset daily rebound study. Public Binance historical klines only."""
import hashlib
import json
import httpx
import pandas as pd
from .archive24 import DAY, parse
from .catalog24 import get
from .panel26 import DEV, daily, verify_cutoff
from .meta_history import ROOT as PRIOR, atomic
from .runtime import execution_lock

ROOT = PRIOR.parent/"phase55"
TEST = tuple(s+"USDT" for s in "ANKR CELR CVC DGB NKN SC SKL DUSK".split())
DATES = ("2021-01-01","2023-01-01","2023-07-01","2024-01-01","2025-08-01")
START,CAL,VALID,BLIND,END = [int(pd.Timestamp(d,tz="UTC").timestamp()*1000) for d in DATES]
DESIGN = dict(version=1,dev=DEV,test=TEST,dates=DATES,fee=.0015,stress=.00225,
              signal="daily rebound with nonpositive 7,14,28 day returns",
              entry="one full day after close, next open to following open",
              methods=["logistic","boost"],thresholds=[.4,.45,.5,.55,.6],
              selection="highest validation net per opportunity after sigmoid calibration, min 100 accepted",
              embargo=1)
RAW = json.dumps(DESIGN,sort_keys=True)
ID = hashlib.sha256(RAW.encode()).hexdigest()


def register():
    verify_cutoff()
    if set(TEST)&set(DEV) or len(set(DEV+TEST))!=48:
        raise ValueError("Invalid cohort")
    ROOT.mkdir(exist_ok=True,parents=True)
    path = ROOT/"protocol.json"
    if not path.exists():
        with path.open("x",encoding="utf8") as out:
            out.write(RAW)
    if path.read_text(encoding="utf8")!=RAW:
        raise ValueError("Protocol changed")


def download():
    register()
    first = BLIND-35*DAY
    with execution_lock(ROOT/"download"), httpx.Client(timeout=30) as client:
        for s in TEST:
            path = ROOT/(s+".json")
            if path.exists():
                continue
            raw = get(client,"klines",symbol=s,interval="1d",startTime=first,endTime=END-1,limit=1000)
            rows = [parse(r,first,END) for r in raw if float(r[7])>0]
            if not rows:
                print(s,"unavailable")
                continue
            atomic(path,rows)
            print(s,len(rows),flush=True)


def history(s):
    if s in DEV:
        return daily(s)
    if s not in TEST:
        raise ValueError("Unregistered symbol")
    return pd.DataFrame(json.loads((ROOT/(s+".json")).read_text()),
                        columns="t open high low close volume buy".split()).set_index("t")


if __name__=="__main__":
    download()
