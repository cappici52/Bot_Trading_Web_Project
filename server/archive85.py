"""Independent historical panels only. Reuse the provider cooldown and checksum reader."""
from contextlib import closing
import hashlib
import json

import httpx

from . import archive81 as a
from .archive61 import checked
from .meta_history import BASE, get, now_ms, atomic
from .runtime import execution_lock

ROOT = a.ROOT.parent/"phase85"
PLAN = dict(version=1, windows=a.WINDOWS, size=7, floor=1_000_000,
            universe="Phase24 non-training turnover ranks 16-22, prior 30 UTC days. No substitutions.",
            primary="Monthly Phase80 vs equally split basket. Phase74 and 79 diagnostic.",
            slots="Reserve first pullback-volume per 168h before checking outcomes. Phase74 regime. "
                  "Fixed initial sleeve times policy weight for A/B/C. Independent stops. "
                  "C takes positive 24h peers, D holds 5%, E cash. Minimum entry 5 USDT.",
            tests="Both extension panels, stressed 1.5x, paired 14-day blocks .05/28, "
                  "positive halves, >=50 entries, >=20 dates, DD <=30%, no promotion.")


def extension(db, cut, original):
    rows = db.execute("SELECT s,AVG(v) FROM bars WHERE t>=? AND t<? AND t%?=0 AND v>0 "
                      "GROUP BY s HAVING COUNT(DISTINCT t)=30 AND COUNT(*)=30 AND AVG(v)>=? "
                      "ORDER BY AVG(v) DESC,s", (cut-30*a.DAY,cut,a.DAY,PLAN["floor"]))
    ranked = [s for s,_ in rows if s in a.PANEL and s not in a.TRAIN]
    if ranked[:15]!=original or len(ranked)<22:
        raise ValueError("Incomplete turnover ranking")
    return ranked[15:22]


def register():
    groups = a.register()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"protocol"), closing(a.open_readonly(a.DB)) as db:
        old = {k:[s for s,_ in g] for k,g in groups.items()}
        new = {k:extension(db,a.timestamp(a.WINDOWS[k][0]),v) for k,v in old.items()}
        data = dict(plan=PLAN,original=old,extension=new)
        path = ROOT/"protocol.json"
        if not path.exists():
            atomic(path,data)
        if json.loads(path.read_text())!=data:
            raise ValueError("Phase 85 protocol changed")
        return data


def download():
    groups = register()["extension"]
    (a.ROOT/"archive").mkdir(exist_ok=True,parents=True)
    with execution_lock(a.ROOT/"download"), httpx.Client(timeout=45) as client:
        for folder in (a.ROOT,a.archive61.ROOT,a.archive73.ROOT):
            path = folder/"cooldown.json"
            if path.exists() and json.loads(path.read_text())>now_ms():
                raise ValueError("Provider cooldown")
        for key,group in groups.items():
            for symbol in group:
                for m in a.months(key):
                    path = a.location(symbol,m)
                    if not path.exists():
                        url = f"{BASE}/{symbol}/1m/{path.name}"
                        digest = get(client,url+".CHECKSUM",a.ROOT).decode().split()[0]
                        raw = get(client,url,a.ROOT)
                        if hashlib.sha256(raw).hexdigest()!=digest:
                            raise ValueError("Checksum mismatch")
                        path.with_suffix(".sha256").write_text(digest)
                        tmp = path.with_suffix(".part")
                        tmp.write_bytes(raw)
                        tmp.replace(path)
                    checked(path,m)
                print(key,symbol,"verified",flush=True)


if __name__=="__main__":
    download()
