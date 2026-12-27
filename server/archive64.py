"""Frozen market filters on two disjoint pre-Phase-63 panels."""
import hashlib
import json
import httpx
import pandas as pd

from .archive63 import (ROOT as PRIOR, ID as PRIOR_ID, DEV, TEST, START, STEP, BASE, get,
                        checked, now_ms, execution_lock, verify_cutoff)

ROOT = PRIOR.parent/"phase64"
BTC = "BTCUSDT"
PANELS = {
    "first": ("2022-05-01","2022-09-01","ATOM ETC TRX XLM FIL ALGO"),
    "second": ("2022-11-01","2023-03-01","UNI AAVE BCH EOS VET THETA"),
}
FILTERS = ("btc","adx","vol","combined")
PLAN = dict(version=1,source=PRIOR_ID,panels=PANELS,exit="mean15",filters=FILTERS,
            rules=["BTC outside 7d +/-5%","asset Wilder ADX14 >=25",
                   "asset 42-bar population return SD > prior 84-bar median of that SD",
                   "all three"],warmup="one calendar month",missing="restart after any 15m gap",
            compare="same opportunities, skipped slots cash, no selection after inspection",
            gates="both panels: 50 trades, 20 dates, positive halves, stressed lower bounds "
                  "against cash and original >0 at .05/16 with 10000 paired seven-day blocks")
RAW = json.dumps(PLAN,sort_keys=True)
ID = hashlib.sha256(RAW.encode()).hexdigest()


def window(key):
    a,b,names = PANELS[key]
    start,end = [pd.Timestamp(d,tz="UTC") for d in (a,b)]
    months = pd.date_range(start-pd.DateOffset(months=1),end,freq="MS",inclusive="left")
    return (int(start.timestamp()*1000),int(end.timestamp()*1000),
            tuple(s+"USDT" for s in names.split()),months)


def register():
    verify_cutoff()
    a,b = map(window,PANELS)
    assets = a[2]+b[2]
    if len(set(assets))!=12 or set(assets)&set(DEV+TEST) or not a[1]<=b[0]<b[1]<=START:
        raise ValueError("Panels overlap")
    ROOT.mkdir(parents=True,exist_ok=True)
    path = ROOT/"protocol.json"
    if not path.exists():
        with path.open("x",encoding="utf8") as out:
            out.write(RAW)
    if path.read_text(encoding="utf8")!=RAW:
        raise ValueError("Protocol changed")


def download():
    register()
    with execution_lock(ROOT/"download"), httpx.Client(timeout=40) as client:
        limit = ROOT/"cooldown.json"
        if limit.exists() and json.loads(limit.read_text())>now_ms():
            raise ValueError("Provider cooldown")
        for key in PANELS:
            _,_,assets,months = window(key)
            for symbol in (BTC,*assets):
                for month in months:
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
                print(key,symbol,"verified",flush=True)


def history(key,symbol):
    _,_,assets,months = window(key)
    if symbol not in (BTC,*assets):
        raise ValueError("Outside panel")
    return pd.concat([checked(ROOT/f"{symbol}-15m-{m:%Y-%m}.zip",m) for m in months],
                     verify_integrity=True)


if __name__=="__main__":
    download()
