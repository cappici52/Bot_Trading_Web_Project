"""Checksum-verified public minute candles for offline scanner research."""
import hashlib
import json
import httpx
import pandas as pd
from .edge_history import ROOT as OLD, verify_cutoff
from .meta_history import BASE, execution_lock, get, now_ms, parse

ROOT = OLD.parent/"phase61"
SYMBOLS = ("BTCUSDT","ETHUSDT","SOLUSDT")
MONTHS = pd.date_range("2024-01-01","2025-07-01",freq="MS",tz="UTC")
MINUTE = 60000


def location(name):
    path = OLD/"archive"/name
    return path if path.is_file() else ROOT/"archive"/name


def checked(path, month):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != path.with_suffix(".sha256").read_text().strip():
        raise ValueError("Checksum mismatch: "+path.name)
    return parse(raw,month,MINUTE)


def download():
    verify_cutoff()
    (ROOT/"archive").mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"download"), httpx.Client(timeout=45) as client:
        limit = ROOT/"cooldown.json"
        if limit.exists() and json.loads(limit.read_text())>now_ms():
            raise ValueError("Provider cooldown")
        for symbol in SYMBOLS:
            for month in MONTHS:
                name = f"{symbol}-1m-{month:%Y-%m}.zip"
                path = location(name)
                if not path.exists():
                    url = f"{BASE}/{symbol}/1m/{name}"
                    sha = get(client,url+".CHECKSUM",ROOT).decode().split()[0]
                    raw = get(client,url,ROOT)
                    if hashlib.sha256(raw).hexdigest()!=sha:
                        raise ValueError(name)
                    path.with_suffix(".sha256").write_text(sha)
                    path.write_bytes(raw)
                checked(path,month)
            print(symbol, "verified", flush=True)


def load(symbol):
    if symbol not in SYMBOLS:
        raise ValueError("Unsupported symbol")
    return pd.concat([checked(location(f"{symbol}-1m-{m:%Y-%m}.zip"),m) for m in MONTHS],
                     verify_integrity=True)


if __name__ == "__main__":
    download()
