"""Pinned Binance Spot minute archive, separate from ongoing studies."""
import hashlib
import json

import httpx
import pandas as pd

from . import archive61, archive73
from .edge_history import END, verify_cutoff
from .meta_history import BASE, get, now_ms, execution_lock

ROOT = archive73.ROOT.parent/"phase101"
EXTRA = {"BNBUSDT":"BNB","XRPUSDT":"XRP","LTCUSDT":"Litecoin"}
TICKS = dict(BTCUSDT=.01,ETHUSDT=.01,SOLUSDT=.01,BNBUSDT=.1,XRPUSDT=.0001,LTCUSDT=.01)
MONTHS = pd.date_range(pd.Timestamp("2021-11-01",tz="UTC"), END, freq="MS", inclusive="left")
PLAN = dict(version=1, ticks=TICKS, start="2022-01-01", end="2025-08-01",
            frames={"1h":["SWING"],"4h":["SWING"],"1d":["BREAKOUT","SWING"]},
            policy="Phase 100 v1, complete UTC days only, restart warm-up after gaps",
            segments=["2022","2023","2024","2025"], family=24)


def location(symbol,m):
    if symbol not in TICKS or m not in MONTHS:
        raise ValueError("Outside registered study")
    name = f"{symbol}-1m-{m:%Y-%m}.zip"
    if symbol in archive61.SYMBOLS:
        old = archive73.location(symbol,m) if m.year<2024 else archive61.location(name)
        if old.is_file():
            return old
    return ROOT/"archive"/name


def register():
    verify_cutoff()
    (ROOT/"archive").mkdir(exist_ok=True,parents=True)
    protocol = ROOT/"protocol.json"
    if not protocol.exists():
        with protocol.open("x") as f:
            json.dump(PLAN,f)
    if json.loads(protocol.read_text())!=PLAN:
        raise ValueError("Phase 101 protocol changed")


def download():
    register()
    with execution_lock(ROOT/"download"), httpx.Client(timeout=45) as client:
        for folder in (ROOT,archive73.ROOT,archive61.ROOT):
            limit = folder/"cooldown.json"
            if limit.exists() and json.loads(limit.read_text())>now_ms():
                raise ValueError("Provider cooldown")
        for month in reversed(MONTHS):
            for symbol in TICKS:
                path = location(symbol,month)
                if path.exists():
                    continue
                url = f"{BASE}/{symbol}/1m/{path.name}"
                digest = get(client,url+".CHECKSUM",ROOT).decode().split()[0]
                raw = get(client,url,ROOT)
                if hashlib.sha256(raw).hexdigest()!=digest:
                    raise ValueError("Archive checksum mismatch")
                path.with_suffix(".sha256").write_text(digest)
                path.write_bytes(raw)
            print(month.date(),flush=True)


if __name__=="__main__":
    download()
