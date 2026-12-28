"""Two additional fixed historical quarters from Binance public spot archives."""
import hashlib
import httpx
import json
import pandas as pd

from .archive61 import ROOT as PRIOR, SYMBOLS, BASE, checked, verify_cutoff, get, now_ms
from .runtime import execution_lock

ROOT = PRIOR.parent/"phase73"
WINDOWS = {"q2": ("2022-04-01","2022-07-01"), "q4": ("2023-10-01","2024-01-01")}


def months(key):
    first,end = WINDOWS[key]
    return pd.date_range(first,end,freq="MS",inclusive="left",tz="UTC")


def location(symbol, month):
    return ROOT/"archive"/f"{symbol}-1m-{month:%Y-%m}.zip"


def download():
    verify_cutoff()
    (ROOT/"archive").mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"download"), httpx.Client(timeout=45) as client:
        for folder in (ROOT, PRIOR):
            limit = folder/"cooldown.json"
            if limit.exists() and json.loads(limit.read_text())>now_ms():
                raise ValueError("Provider cooldown")
        for key in WINDOWS:
            for month in months(key):
                for symbol in SYMBOLS:
                    path = location(symbol,month)
                    if not path.exists():
                        url = f"{BASE}/{symbol}/1m/{path.name}"
                        checksum = get(client,url+".CHECKSUM",ROOT).decode().split()[0]
                        raw = get(client,url,ROOT)
                        if hashlib.sha256(raw).hexdigest()!=checksum:
                            raise ValueError("Checksum mismatch")
                        path.with_suffix(".sha256").write_text(checksum)
                        path.write_bytes(raw)
                    checked(path,month)
                print(month.date(),"verified",flush=True)


def load(key,symbol):
    if symbol not in SYMBOLS:
        raise ValueError("Outside study")
    return pd.concat([checked(location(symbol,m),m) for m in months(key)],verify_integrity=True)


if __name__=="__main__":
    download()
