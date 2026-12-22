"""Phase 18 historical input. Only complete months before all Phase 17 holdouts."""
import hashlib
import json
import sqlite3
from contextlib import closing

import httpx
import pandas as pd

from .engine import now_ms
from .horizons import STYLES, SYMBOLS
from .meta_history import BASE, ROOT as PRIOR, atomic, get, parse, roll
from .runtime import execution_lock
from .strategy_forward import open_readonly

ROOT = PRIOR.parent/"phase18"
END = pd.Timestamp("2025-08-01",tz="UTC")
LIMIT = int(END.timestamp()*1000)


def verify_cutoff(prior=PRIOR):
    if (prior/"sealed.sqlite3").exists():
        with closing(open_readonly(prior/"sealed.sqlite3")) as ledger:
            earliest = ledger.execute("SELECT min(start) FROM tests").fetchone()[0]
            if earliest is not None and earliest<LIMIT:
                raise ValueError("Protected Phase 17 window overlaps research")


def schedule():
    for i in range(44):
        start = END-pd.DateOffset(months=44-i)
        role = "D" if i<14 else "C" if i<32 else "B" if i<38 else "A"
        yield start,STYLES[role]


def prepare(root=ROOT,prior=PRIOR):
    verify_cutoff(prior)
    folder = root/"archive"
    folder.mkdir(exist_ok=True,parents=True)
    with execution_lock(root/"download"), httpx.Client(timeout=30) as client:
        cooldown = root/"cooldown.json"
        if cooldown.exists() and json.loads(cooldown.read_text())>now_ms():
            raise ValueError("Provider cooldown")
        checks = {}
        old = prior/"manifest.json"
        if old.is_file():
            checks = {name:sha for name,sha,_ in json.loads(old.read_text())["files"]}
        rows = []
        tmp = root/"history.partial.sqlite3"
        with closing(sqlite3.connect(tmp)) as db:
            db.execute("CREATE TABLE IF NOT EXISTS bars(symbol,role,t INTEGER,o,h,l,c,v,buy,PRIMARY KEY(role,symbol,t))")
            for start,style in schedule():
                for s in SYMBOLS:
                    name = f"{s}-{style.interval}-{start:%Y-%m}.zip"
                    local = folder/name
                    check = local.with_suffix(".sha256")
                    if name in checks and (prior/"archive"/name).is_file():
                        data = (prior/"archive"/name).read_bytes()
                        digest = checks[name]
                    elif local.is_file() and check.is_file():
                        data,digest = local.read_bytes(),check.read_text()
                    else:
                        url = f"{BASE}/{s}/{style.interval}/{name}"
                        digest = get(client,url+".CHECKSUM",root).decode().split()[0]
                        data = get(client,url,root)
                    if hashlib.sha256(data).hexdigest()!=digest:
                        raise ValueError("Invalid archive checksum "+name)
                    bars = parse(data,start,style.step)
                    if name not in checks and not check.exists():
                        local.write_bytes(data)
                        check.write_text(digest)
                    with db:
                        for k,target in STYLES.items():
                            if target.step>=style.step:
                                result = roll(bars,target.step,style.step)
                                db.executemany("INSERT OR REPLACE INTO bars VALUES(?,?,?,?,?,?,?,?,?)",
                                    ((s,k,*r) for r in result.itertuples(name=None)))
                    rows.append([name,digest,len(bars),start.days_in_month*1440//style.minutes-len(bars)])
                print(start.date(),flush=True)
        tmp.replace(root/"history.sqlite3")
        atomic(root/"archive.json",dict(end=LIMIT,files=rows))


def frames(db,role):
    return {s:pd.read_sql_query("SELECT t,o AS open,h AS high,l AS low,c AS close,v AS volume,buy "
                                 "FROM bars WHERE role=? AND symbol=? AND t<? ORDER BY t",db,
                                 params=(role,s,LIMIT),index_col="t") for s in SYMBOLS}


if __name__=="__main__":
    prepare()
