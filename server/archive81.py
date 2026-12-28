"""Point-in-time test panels and local checksum-verified Binance Spot archives."""
from contextlib import closing
import hashlib
import json

import httpx
import pandas as pd

from . import archive61, archive73, phase80
from .archive24 import DB, DAY, PANEL
from .edge_history import END, verify_cutoff
from .meta_history import BASE, atomic, get, now_ms
from .runtime import execution_lock
from .strategy_forward import open_readonly

ROOT = phase80.ROOT.parent/"phase81"
WINDOWS = {"first":["2024-01-01","2024-05-01"],"second":["2024-05-01","2024-09-01"]}
TRAIN = archive61.SYMBOLS
SIZE = 15
PLAN = dict(version=1,prior=phase80.PLAN,windows=WINDOWS,train=list(TRAIN),pool=list(PANEL),
            select="Top 15 non-training symbols in Phase24 by previous 30 full UTC days mean "
                   "quote turnover >=10M USDT, symbol ties. No replacements. First two days warmup.",
            compare="Phase74, frozen 79 and monthly 80 trained on BTC ETH SOL only. "
                    "One equal independent sleeve per test symbol. Original weights inside sleeves. "
                    "Daily close drawdown. No reinvestment across symbols.",
            gates="Both periods per filter: Phase79 gates using daily DD, positive stressed paired "
                  "bounds over cash and baseline, monthly must also beat frozen. Diagnostic only.")


def timestamp(date):
    return int(pd.Timestamp(date,tz="UTC").timestamp()*1000)


def select(db,cut):
    rows = db.execute("SELECT s,AVG(v) FROM bars WHERE t>=? AND t<? AND t%?=0 AND v>0 "
                      "GROUP BY s HAVING COUNT(DISTINCT t)=30 AND COUNT(*)=30 AND AVG(v)>=10000000 "
                      "ORDER BY AVG(v) DESC,s", (cut-30*DAY,cut,DAY))
    picks = [[s,v] for s,v in rows if s in PANEL and s not in TRAIN][:SIZE]
    if len(picks)!=SIZE:
        raise ValueError("Insufficient liquid assets")
    return picks


def register():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"protocol"), closing(open_readonly(DB)) as db:
        groups = {k:select(db,timestamp(d[0])) for k,d in WINDOWS.items()}
        data = dict(plan=PLAN,groups=groups)
        path = ROOT/"protocol.json"
        if not path.exists():
            atomic(path,data)
        if json.loads(path.read_text(encoding="utf8"))!=data:
            raise ValueError("Phase 81 protocol changed")
        return groups


def months(key):
    return pd.date_range(*WINDOWS[key],freq="MS",inclusive="left",tz="UTC")


def location(symbol,month):
    if symbol not in PANEL or symbol in TRAIN or month+pd.DateOffset(months=1)>END:
        raise ValueError("Outside eligible panel")
    return ROOT/"archive"/f"{symbol}-1m-{month:%Y-%m}.zip"


def load(key,symbol):
    return pd.concat([archive61.checked(location(symbol,m),m) for m in months(key)],
                     verify_integrity=True)


def download():
    groups = register()
    (ROOT/"archive").mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"download"), httpx.Client(timeout=45) as client:
        for folder in (ROOT,archive61.ROOT,archive73.ROOT):
            path = folder/"cooldown.json"
            if path.exists() and json.loads(path.read_text())>now_ms():
                raise ValueError("Provider cooldown")
        for key,group in groups.items():
            for symbol,_ in group:
                for m in months(key):
                    path = location(symbol,m)
                    if not path.exists():
                        url = f"{BASE}/{symbol}/1m/{path.name}"
                        digest = get(client,url+".CHECKSUM",ROOT).decode().split()[0]
                        raw = get(client,url,ROOT)
                        if hashlib.sha256(raw).hexdigest()!=digest:
                            raise ValueError("Checksum mismatch")
                        path.with_suffix(".sha256").write_text(digest)
                        tmp = path.with_suffix(".part")
                        tmp.write_bytes(raw)
                        tmp.replace(path)
                    archive61.checked(path,m)
                print(key,symbol,"verified",flush=True)


if __name__=="__main__":
    download()
