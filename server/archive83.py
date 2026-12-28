"""Optional verified daily warm-up for gaps in the local Phase 24 database."""
from contextlib import closing
import hashlib
import json

import httpx
import pandas as pd

from . import archive81
from .archive24 import DAY, DB
from .meta_history import BASE, get, now_ms, parse
from .runtime import execution_lock
from .strategy_forward import open_readonly

ROOT = archive81.ROOT.parent/"phase83"


def history(symbol,start):
    with closing(open_readonly(DB)) as db:
        rows = db.execute("SELECT t,c FROM bars WHERE s=? AND t>=? AND t<? ORDER BY t",
                          (symbol,start-200*DAY,start)).fetchall()
    return pd.Series(dict(map(tuple,rows)),dtype=float).reindex(pd.RangeIndex(start-200*DAY,start,DAY))


def months(series):
    return pd.to_datetime(series[series.isna()].index,unit="ms",utc=True).strftime("%Y-%m").unique()


def checked(path,month):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=path.with_suffix(".sha256").read_text().strip():
        raise ValueError("Warm-up checksum mismatch")
    return parse(raw,pd.Timestamp(month+"-01",tz="UTC"),DAY).close


def warmup(symbol,start):
    existing = history(symbol,start)
    for month in months(existing):
        path = ROOT/"archive"/f"{symbol}-1d-{month}.zip"
        if path.exists():
            extra = checked(path,month).reindex(existing.index)
            if ((extra-existing).abs()>1e-8).any():
                raise ValueError("Archive close mismatch")
            existing = existing.fillna(extra)
    return existing


def download():
    groups = archive81.register()
    folder = ROOT/"archive"
    folder.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"download"), httpx.Client(timeout=45) as client:
        for root in (ROOT,archive81.ROOT,archive81.archive61.ROOT,archive81.archive73.ROOT):
            limit = root/"cooldown.json"
            if limit.exists() and json.loads(limit.read_text())>now_ms():
                raise ValueError("Provider cooldown")
        for k,group in groups.items():
            start = archive81.timestamp(archive81.WINDOWS[k][0])+2*DAY
            for symbol,_ in group:
                for month in months(history(symbol,start)):
                    path = folder/f"{symbol}-1d-{month}.zip"
                    if not path.exists():
                        url = f"{BASE}/{symbol}/1d/{path.name}"
                        try:
                            digest = get(client,url+".CHECKSUM",ROOT).decode().split()[0]
                            raw = get(client,url,ROOT)
                        except httpx.HTTPStatusError as exc:
                            if exc.response.status_code!=404:
                                raise
                            print(path.name,"unavailable")
                            continue
                        if hashlib.sha256(raw).hexdigest()!=digest:
                            raise ValueError("Invalid daily archive")
                        path.with_suffix(".sha256").write_text(digest)
                        tmp = path.with_suffix(".part")
                        tmp.write_bytes(raw)
                        tmp.replace(path)
                    print(path.name,len(checked(path,month)),"verified",flush=True)
                missing = warmup(symbol,start).isna().sum()
                if missing:
                    print(symbol,missing,"missing days")


if __name__=="__main__":
    download()
