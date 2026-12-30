"""Local daily ranking inputs, plus a sensitivity cohort of discontinued USDT pairs."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import threading

import httpx

from .archive108 import ROOT as OLD, MONTHS
from .edge_history import verify_cutoff
from .meta_history import BASE, atomic, get, execution_lock, now_ms
from .phase108 import DEV, PLAN as SOURCE

ROOT=OLD.parent/"phase109"
# Delisted or migrated tickers. Ranges only bound archive requests, never ranking features.
EXTRA={"XMRUSDT":("2019-01","2024-02",.01),"WAVESUSDT":("2019-01","2024-06",.001),
       "MATICUSDT":("2019-04","2024-09",.0001),"EOSUSDT":("2018-01","2025-05",.001),
       "SRMUSDT":("2020-08","2022-11",.0001)}
PLAN=dict(version=1,source=SOURCE,dev=DEV,extra={s:list(x) for s,x in EXTRA.items()},
          sizes=[3,5,10,20],minVolume=1_000_000,vol=[.01,.08],minTrain=30,
          weights=dict(volume=.25,liquidity=.2,relative=.25,trend=.2,volatility=.1))


def register():
    verify_cutoff()
    (ROOT/"archive").mkdir(parents=True,exist_ok=True)
    f=ROOT/"protocol.json"
    if not f.exists():
        atomic(f,PLAN)
    if json.loads(f.read_text())!=PLAN:
        raise ValueError("Phase 109 protocol changed")


def files(s):
    start,end,_=EXTRA[s]
    for m in MONTHS:
        if start<=m.strftime("%Y-%m")<=end:
            yield m,ROOT/"archive"/f"{s}-1m-{m:%Y-%m}.zip"


def download():
    register()
    stop=threading.Event()
    with execution_lock(ROOT/"download"),httpx.Client(timeout=60) as client:
        def read(url):
            for root in (ROOT,OLD):
                f=root/"cooldown.json"
                if f.exists() and now_ms()<json.loads(f.read_text()):
                    raise RuntimeError("Binance archive cooldown")
            if stop.is_set():
                raise RuntimeError("Download stopped")
            return get(client,url,ROOT)
        def fetch(s):
            try:
                for m,path in files(s):
                    if path.exists():
                        continue
                    url=f"{BASE}/{s}/1m/{path.name}"
                    try:
                        digest=read(url+".CHECKSUM").decode().split()[0]
                        raw=read(url)
                    except httpx.HTTPStatusError as exc:
                        if exc.response.status_code!=404:
                            raise
                        print("Missing",path.name,flush=True)
                        continue
                    if hashlib.sha256(raw).hexdigest()!=digest:
                        raise ValueError("Archive checksum mismatch")
                    path.with_suffix(".sha256").write_text(digest)
                    tmp=path.with_suffix(".part")
                    tmp.write_bytes(raw)
                    tmp.replace(path)
                (ROOT/(s+".ready")).write_text("ok")
                print(s,"ready",flush=True)
            except Exception:
                stop.set()
                raise
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(fetch,EXTRA))


if __name__=="__main__":
    download()
