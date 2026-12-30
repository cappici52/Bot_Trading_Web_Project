"""Only completed UTC days. Missing minutes invalidate the whole day."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import io
import json
import zipfile

import numpy as np
import pandas as pd

from .archive61 import checked
from .archive108 import location, MONTHS
from .archive109 import ROOT, EXTRA, DEV, PLAN, register, files
from .meta_history import execution_lock
from .paths108 import paths, regimes, load
from .plans100 import DAY, M


def aggregate(frame):
    if frame.index.has_duplicates or not frame.index.is_monotonic_increasing:
        raise ValueError("Unordered minutes")
    counts=frame.groupby(frame.index//DAY).size()
    full=counts.index[counts==1440]
    rows=frame.loc[(frame.index//DAY).isin(full)].to_numpy().reshape(-1,1440,2)
    close=rows[:,:,0]
    return pd.DataFrame(dict(close=close[:,-1],volume=rows[:,:,1].sum(axis=1),
                             close4=close[:,-241]),index=(full+1)*DAY)


def daily(path,m):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=path.with_suffix(".sha256").read_text().strip():
        raise ValueError(path.name)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if len(z.infolist())!=1 or z.infolist()[0].file_size>32_000_000:
            raise ValueError(path.name)
        with z.open(z.infolist()[0]) as stream:
            d=pd.read_csv(stream,header=None,usecols=[0,4,6,7])
    scale=1000 if m.year>=2025 else 1
    t,end=d.pop(0),d.pop(6)
    valid=(t%(scale*M)==0)&(end==t+scale*M-1)
    d=d.loc[valid].copy()
    d.index=t.loc[valid]//scale
    if (d.empty
            or d.index.min()<m.value//1_000_000 or d.index.max()>=(m+pd.DateOffset(months=1)).value//1_000_000
            or not np.isfinite(d.to_numpy()).all() or (d[4]<=0).any() or (d[7]<0).any()):
        raise ValueError(path.name)
    return aggregate(d)


def prepare(s):
    out=ROOT/(s+".csv")
    if out.exists():
        return s
    pairs=files(s) if s in EXTRA else ((m,location(s,m)) for m in MONTHS)
    values=pd.concat([daily(p,m) for m,p in pairs if p.exists()],verify_integrity=True)
    tmp=out.with_suffix(".part")
    values.to_csv(tmp)
    tmp.replace(out)
    return s


def init(states):
    global _states
    _states=states


def legacy(s):
    if not (ROOT/(s+".ready")).exists():
        raise ValueError("Run server.archive109 first")
    frame=pd.concat([checked(p,m) for m,p in files(s) if p.exists()],verify_integrity=True)
    events=paths(frame,EXTRA[s][2],_states)
    closes=frame.close.loc[frame.index%DAY==DAY-M]
    daily_close={str(i+M):v for i,v in closes.items()}
    arrays={str(i):t.pop("marks") for i,t in enumerate(events)}
    meta=dict(plan=PLAN,symbol=s,rows=events,daily=daily_close)
    tmp=ROOT/(s+".tmp.npz")
    np.savez_compressed(tmp,**arrays,meta=json.dumps(meta,allow_nan=False))
    tmp.replace(ROOT/(s+".npz"))
    return prepare(s)


def run():
    register()
    with execution_lock(ROOT/"inputs"):
        with ProcessPoolExecutor(3) as pool:
            for s in pool.map(prepare,DEV):
                print(s,flush=True)
        missing=[s for s in EXTRA if not (ROOT/(s+".npz")).exists() or not (ROOT/(s+".csv")).exists()]
        if missing:
            states=regimes(load("BTCUSDT"))
            with ProcessPoolExecutor(2,initializer=init,initargs=(states,)) as pool:
                for s in pool.map(legacy,missing):
                    print(s,flush=True)


if __name__=="__main__":
    run()
