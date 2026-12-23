"""Reserve evidence after existing experiments and publish a single final report."""
from contextlib import closing
import hashlib
from pathlib import Path
import pandas as pd

from .confirm19 import read
from .engine import now_ms
from .history23 import align,SYMBOLS,WARMUP,open_readonly
from .horizons import ROOT as SOURCE
from .study23 import evaluate,ROOT,HOUR,DAY,atomic,execution_lock


def fingerprint():
    h = hashlib.sha256()
    for module in ("history","regime","crash","budget","strength","vol","rebalance","study","seal"):
        h.update(Path(__file__).with_name(module+"23.py").read_bytes().replace(b"\r\n",b"\n"))
    return h.hexdigest()


def check(root=ROOT,source=SOURCE/"history.sqlite3",at=None):
    at = now_ms() if at is None else at
    with execution_lock(root/"evidence"):
        path = root/"protocol.json"
        plan = read(path)
        if not plan:
            prior = read(root.parent/"phase19"/"protocol.json") or {}
            long = read(root.parent/"phase15.review.json") or {}
            boundary = max(at,prior.get("release",0),long.get("started",0)+90*DAY)
            warm = (boundary//DAY+1)*DAY
            start = warm+WARMUP*HOUR
            plan = dict(warm=warm,start=start,end=start+180*DAY,release=start+181*DAY,sha=fingerprint())
            atomic(path,plan)
        if plan["sha"]!=fingerprint():
            raise ValueError("Frozen policy changed")
        final = root/"confirmation.json"
        if at<plan["release"]:
            return plan,None
        if not final.exists():
            lo,hi = plan["start"],plan["end"]
            with closing(open_readonly(source)) as db:
                db.execute("BEGIN")
                markets = {s:pd.read_sql_query("SELECT t,o AS open,c AS close FROM bars WHERE symbol=? "
                             "AND interval='1h' AND t>=? AND t<? ORDER BY t",db,
                             params=(s,plan["warm"],hi),index_col="t") for s in SYMBOLS}
            common = set.intersection(*(set(b.index) for b in markets.values()))
            coverage = sum(lo<=t<hi for t in common)*HOUR/(hi-lo)
            if coverage<.95 or lo not in common or hi-HOUR not in common:
                result = dict(coverage=coverage,insufficient=True)
            else:
                result = dict(coverage=coverage,insufficient=False,
                              **evaluate(*align(markets,lo,hi),lo,hi))
            atomic(final,result)
        return plan,read(final)
