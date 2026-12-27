"""Registered 4h BUY comparison. All data predates the Phase 62 evaluation window."""
import hashlib
import json

import httpx
import pandas as pd

from .history25 import (SYMBOLS as DEV, STEP, ROOT as PRIOR, END as SPLIT, BASE, get,
                        execution_lock, now_ms, parse, verify_cutoff, load as development)
from .phase61 import TEST as END
from .archive61 import load as minute_history
from .replay61 import bars

ROOT = PRIOR.parent/"phase63"
TEST = tuple(s+"USDT" for s in "ADA DOGE AVAX LINK DOT NEAR".split())
START = 1690848000000
MONTHS = pd.date_range("2024-07-01","2025-03-01",freq="MS",tz="UTC")
RULES = {"mean1":(1,"mean"),"two1":(1,"2R"),"mean15":(1.5,"mean"),"two15":(1.5,"2R")}
PLAN = dict(version=1,dev=DEV,test=TEST,dates=[START,SPLIT,END],step=STEP,
            entry="4h close below SMA20 minus two population SD, next open, Phase 62 cost guard",
            exit=RULES,hold=32,normal=.0015,stress=.00225,
            regime="BTC 7-day return >5%, <-5%, otherwise sideways",
            select="highest mean stressed net on all development signals, fixed rule order on ties",
            inference="selected only, 10000 paired 7-day blocks, one-sided .05/2 vs cash and original",
            gates="50 entries, 20 dates, both halves net positive, positive stressed and incremental lower bounds")
RAW = json.dumps(PLAN,sort_keys=True)
ID = hashlib.sha256(RAW.encode()).hexdigest()


def register():
    verify_cutoff()
    if set(DEV)&set(TEST) or len(set(DEV+TEST))!=12 or SPLIT>=END:
        raise ValueError("Invalid panels")
    ROOT.mkdir(parents=True,exist_ok=True)
    path = ROOT/"protocol.json"
    if not path.exists():
        with path.open("x",encoding="utf8") as out:
            out.write(RAW)
    if path.read_text(encoding="utf8")!=RAW:
        raise ValueError("Protocol changed")


def checked(path, month):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=path.with_suffix(".sha256").read_text().strip():
        raise ValueError("Checksum mismatch "+path.name)
    return parse(raw,month,STEP)


def download():
    register()
    with execution_lock(ROOT/"download"), httpx.Client(timeout=40) as client:
        limit = ROOT/"cooldown.json"
        if limit.exists() and json.loads(limit.read_text())>now_ms():
            raise ValueError("Provider cooldown")
        for symbol in TEST:
            for month in MONTHS:
                name = f"{symbol}-15m-{month:%Y-%m}.zip"
                path = ROOT/name
                if not path.exists():
                    url = f"{BASE}/{symbol}/15m/{name}"
                    sha = get(client,url+".CHECKSUM",ROOT).decode().split()[0]
                    raw = get(client,url,ROOT)
                    if hashlib.sha256(raw).hexdigest()!=sha:
                        raise ValueError(name)
                    path.with_suffix(".sha256").write_text(sha)
                    path.write_bytes(raw)
                checked(path,month)
            print(symbol,"verified",flush=True)


def history(symbol,held):
    if not held and symbol in DEV:
        return development(symbol)
    if not held:
        raise ValueError("Outside development panel")
    first = int(MONTHS[0].timestamp()*1000)
    if symbol=="BTCUSDT":
        x = bars(minute_history(symbol).loc[first:END-1],15)
    elif symbol in TEST:
        x = pd.concat([checked(ROOT/f"{symbol}-15m-{m:%Y-%m}.zip",m) for m in MONTHS])
    else:
        raise ValueError("Outside test panel")
    if not x.index.equals(pd.RangeIndex(first,END,STEP)):
        raise ValueError("Incomplete candles "+symbol)
    return x


if __name__=="__main__":
    download()
