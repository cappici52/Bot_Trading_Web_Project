"""Separate public archive for the fourteen additions. No credentials."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import threading

import httpx

from . import archive101
from .edge_history import verify_cutoff
from .meta_history import BASE, atomic, execution_lock, get, now_ms

ROOT = archive101.ROOT.parent/"phase102"
NEW = {"ADAUSDT":"Cardano","DOGEUSDT":"Dogecoin","AVAXUSDT":"Avalanche","LINKUSDT":"Chainlink",
       "DOTUSDT":"Polkadot","BCHUSDT":"Bitcoin Cash","NEARUSDT":"NEAR","ATOMUSDT":"Cosmos",
       "UNIUSDT":"Uniswap","ETCUSDT":"Ethereum Classic","FILUSDT":"Filecoin","TRXUSDT":"TRON",
       "XLMUSDT":"Stellar","AAVEUSDT":"Aave"}
TICKS = dict(archive101.TICKS,ADAUSDT=.0001,DOGEUSDT=.00001,AVAXUSDT=.001,LINKUSDT=.001,
             DOTUSDT=.001,BCHUSDT=.1,NEARUSDT=.001,ATOMUSDT=.001,UNIUSDT=.001,ETCUSDT=.01,
             FILUSDT=.0001,TRXUSDT=.0001,XLMUSDT=.0001,AAVEUSDT=.01)
PLAN = dict(archive101.PLAN,ticks=TICKS,family=80,version=2)


def location(symbol,month):
    if symbol in NEW and month in archive101.MONTHS:
        return ROOT/"archive"/f"{symbol}-1m-{month:%Y-%m}.zip"
    return archive101.location(symbol,month)


def register():
    verify_cutoff()
    (ROOT/"archive").mkdir(parents=True,exist_ok=True)
    path = ROOT/"protocol.json"
    if not path.exists():
        atomic(path,PLAN)
    if json.loads(path.read_text())!=PLAN:
        raise ValueError("Phase 102 protocol changed")


def download():
    register()
    stop=threading.Event()
    with execution_lock(ROOT/"download"),httpx.Client(timeout=45) as client:
        def fetch(symbol):
            for m in archive101.MONTHS:
                if stop.is_set():
                    return
                path=location(symbol,m)
                if path.exists():
                    continue
                url=f"{BASE}/{symbol}/1m/{path.name}"
                try:
                    for root in (archive101.ROOT,ROOT):
                        limit=root/"cooldown.json"
                        if limit.exists() and json.loads(limit.read_text())>now_ms():
                            raise ValueError("Provider cooldown")
                    digest=get(client,url+".CHECKSUM",ROOT).decode().split()[0]
                    if stop.is_set():
                        return
                    raw=get(client,url,ROOT)
                    if hashlib.sha256(raw).hexdigest()!=digest:
                        raise ValueError("Checksum mismatch")
                    path.with_suffix(".sha256").write_text(digest)
                    tmp=path.with_suffix(".part")
                    tmp.write_bytes(raw)
                    tmp.replace(path)
                except Exception:
                    stop.set()
                    raise
            print(symbol,"ready",flush=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(fetch,NEW))


if __name__=="__main__":
    download()
