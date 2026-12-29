"""Public Binance Spot checksummed archives only. Nothing enters the live feed."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import threading
import time

import httpx
import pandas as pd

from . import archive102,archive101
from .edge_history import verify_cutoff
from .meta_history import BASE,REST,atomic,get,execution_lock,now_ms
from .paths107 import PLAN as PORTFOLIO

ROOT=archive102.ROOT.parent/"phase108"
NEW="ALGO VET THETA NEO EGLD SNX SAND MANA GALA AXS APT OP ARB INJ RUNE SUI SEI TIA IMX LDO GRT CRV ZEC KSM QNT ICP FET ENS FLOW CHZ".split()
STEPS=[4,6,4,3,3,4,5,4,6,3,4,4,4,3,3,4,5,4,4,4,5,4,1,2,2,3,4,2,5,5]
TICKS={**archive102.TICKS,**{s+"USDT":10.**-n for s,n in zip(NEW,STEPS,strict=True)}}
FINAL=[s+"USDT" for s in NEW[-10:]]
MONTHS=pd.date_range("2018-01-01","2025-07-01",freq="MS",tz="UTC")
PLAN=dict(version=1,portfolio=PORTFOLIO,ticks=TICKS,final=FINAL,finalStart="2024-08-01",
          end="2025-08-01",folds=[2022,2023,2024,2025],minimum=30,capital=10000,
          variants=["break","retest","btc"],scales=[1,1.5,2,3],draws=10000,seed=108,
          rank="return - max drawdown - negative calendar year fraction * 0.1",
          market="daily BTC regime at UTC midnight",warmup=20)


def register():
    verify_cutoff()
    (ROOT/"archive").mkdir(parents=True,exist_ok=True)
    path=ROOT/"protocol.json"
    if not path.exists():
        atomic(path,PLAN)
    if json.loads(path.read_text())!=PLAN:
        raise ValueError("Phase 108 protocol changed")


def location(s,m):
    if s not in TICKS or m not in MONTHS:
        raise ValueError("Outside study")
    if s in archive102.TICKS and m in archive101.MONTHS:
        existing=archive102.location(s,m)
        if existing.exists():
            return existing
    return ROOT/"archive"/f"{s}-1m-{m:%Y-%m}.zip"


def download():
    register()
    stop=threading.Event()
    with execution_lock(ROOT/"download"),httpx.Client(timeout=55,limits=httpx.Limits(max_connections=8)) as client:
        def read(url):
            for attempt in range(4):
                if stop.is_set():
                    raise RuntimeError("Download paused")
                for folder in (ROOT,archive102.ROOT,archive101.ROOT):
                    path=folder/"cooldown.json"
                    if path.exists() and json.loads(path.read_text())>now_ms():
                        raise RuntimeError("Provider cooldown")
                try:
                    return get(client,url,ROOT)
                except httpx.HTTPStatusError as e:
                    if e.response.status_code<500 or attempt==3:
                        raise
                except httpx.TransportError:
                    if attempt==3:
                        raise
                time.sleep(2**(attempt+1))
        def fetch(s):
            try:
                first=ROOT/(s+".start")
                if not first.exists():
                    raw=read(f"{REST}/klines?symbol={s}&interval=1d&startTime=1514764800000&endTime=1754006399999&limit=1")
                    first.write_text(str(pd.Timestamp(json.loads(raw)[0][0],unit="ms",tz="UTC").date())[:7])
                for m in MONTHS:
                    if stop.is_set():
                        return
                    if m.strftime("%Y-%m")<first.read_text():
                        continue
                    path=location(s,m)
                    if path.exists() and path.with_suffix(".sha256").exists():
                        continue
                    url=f"{BASE}/{s}/1m/{path.name}"
                    try:
                        digest=read(url+".CHECKSUM").decode().split()[0]
                        raw=read(url)
                    except httpx.HTTPStatusError as e:
                        if e.response.status_code!=404:
                            raise
                        print("Missing",path.name,flush=True)
                        continue
                    if hashlib.sha256(raw).hexdigest()!=digest:
                        raise ValueError(path.name)
                    path.with_suffix(".sha256").write_text(digest)
                    tmp=path.with_suffix(".part")
                    tmp.write_bytes(raw)
                    tmp.replace(path)
                (ROOT/(s+".ready")).write_text("ok")
                print(s,"ready",flush=True)
            except Exception:
                stop.set()
                raise
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(fetch,TICKS))


if __name__=="__main__":
    download()
