"""Immutable development sample. No order or price feed interfaces."""
import hashlib
import json
import shutil
import httpx
import pandas as pd
from .meta_history import BASE, ROOT as PRIOR, parse, get, execution_lock, now_ms
from .edge_history import verify_cutoff

ROOT = PRIOR.parent/"phase25"
SYMBOLS = ("BTCUSDT","ETHUSDT","BNBUSDT","LTCUSDT","SOLUSDT","XRPUSDT")
STEP = 900_000
MONTHS = pd.date_range("2023-07-01","2024-07-01",freq="MS",tz="UTC")
END = 1722470400000


def fetch():
    verify_cutoff()
    folder = ROOT/"archive"
    folder.mkdir(parents=True,exist_ok=True)
    with execution_lock(ROOT/"download"), httpx.Client(timeout=30) as c:
        cooldown = ROOT/"cooldown.json"
        if cooldown.exists() and json.loads(cooldown.read_text())>now_ms():
            raise ValueError("Provider cooldown")
        for s in SYMBOLS:
            for m in MONTHS:
                name = f"{s}-15m-{m:%Y-%m}.zip"
                path = folder/name
                check = path.with_suffix(".sha256")
                if path.exists() and check.exists():
                    continue
                if shutil.disk_usage(ROOT).free<512*1024**2:
                    raise OSError("Low disk")
                old = PRIOR/"archive"/name
                if old.exists() and old.with_suffix(".sha256").exists():
                    data = old.read_bytes()
                    sha = old.with_suffix(".sha256").read_text()
                else:
                    url = f"{BASE}/{s}/15m/{name}"
                    sha = get(c,url+".CHECKSUM",ROOT).decode().split()[0]
                    data = get(c,url,ROOT)
                if hashlib.sha256(data).hexdigest()!=sha:
                    raise ValueError(name)
                parse(data,m,STEP)
                path.write_bytes(data)
                check.write_text(sha)


def load(s):
    parts = []
    for m in MONTHS:
        path = ROOT/"archive"/f"{s}-15m-{m:%Y-%m}.zip"
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=path.with_suffix(".sha256").read_text():
            raise ValueError("Checksum mismatch")
        parts.append(parse(raw,m,STEP))
    bars = pd.concat(parts)
    if not bars.index.equals(pd.RangeIndex(int(MONTHS[0].timestamp()*1000),END,STEP)):
        raise ValueError("Incomplete series "+s)
    return bars


def aggregate(bars, n):
    groups = bars.groupby(bars.index//(STEP*n))
    x = groups.agg(dict(open="first",high="max",low="min",close="last",volume="sum",buy="sum"))
    x = x[groups.size()==n]
    x.index *= n*STEP
    return x


if __name__=="__main__":
    fetch()
    for symbol in SYMBOLS:
        print(symbol,len(load(symbol)))
