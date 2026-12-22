"""One prospective offline evaluation. No broker or simulator access."""
from contextlib import closing
import json
import pandas as pd

from .edge_study import digest, metrics, blockers
from .engine import now_ms
from .filter19 import predict, evaluate, atomic
from .horizons import ROOT as SOURCE, DAY
from .research19 import ROOT, ROLES, STYLES, SYMBOLS, execution_lock, opportunities, open_readonly, take


def read(path):
    return json.loads(path.read_text(encoding="utf8")) if path.exists() else None


def freeze(root,at):
    path = root/"protocol.json"
    fingerprint = digest(root/"research.json")
    if not path.exists():
        start = (at//DAY+1)*DAY
        atomic(path,dict(start=start,end=start+60*DAY,release=start+61*DAY,sha=fingerprint))
    plan = read(path)
    if plan["sha"]!=fingerprint:
        raise ValueError("Frozen models changed")
    return plan


def evaluate_role(db,r,plan,item):
    lo,hi = plan["start"],plan["end"]
    style = STYLES[r]
    markets = {s:pd.read_sql_query("SELECT t,o AS open,h AS high,l AS low,c AS close,v AS volume "
                "FROM bars WHERE symbol=? AND interval=? AND t>=? AND t<? ORDER BY t",db,
                params=(s,style.interval,lo,hi),index_col="t") for s in SYMBOLS}
    coverage = min(len(x)*style.step/(hi-lo) for x in markets.values())
    if coverage<.95:
        return dict(coverage=coverage,blocked=["coverage"])
    events = opportunities(markets,r)
    if events.empty:
        return dict(coverage=coverage,blocked=["sample"])
    model = item["model"]
    chosen = take(events,predict(events,model)>=model["threshold"])
    outcome = evaluate(events,model)
    t = chosen.copy()
    # Bound unobserved intrabar lows by at least the realized loss plus modeled friction.
    t["adverse"] = ((1+t.mae)*(1+t.net)/(1+t.gross)-1).clip(upper=t.net)
    t["state"] = "all"
    scores = metrics(t,lo,hi,detail=True)
    v = item["validation"]
    valid = (v["chosen"]["stress"] or 0)>0 and v["brier"]<v["constant"]
    rejected = blockers(dict(valid=valid),scores)
    if outcome["brier"]>=outcome["constant"] or (outcome["chosen"]["mean"] or 0)<=outcome["base"]["mean"]:
        rejected.append("baseline")
    return dict(coverage=coverage,blocked=rejected,metrics=scores,**outcome)


def check(root=ROOT,source=SOURCE/"history.sqlite3",at=None):
    at = now_ms() if at is None else at
    with execution_lock(root/"confirmation"):
        plan = freeze(root,at)
        final = root/"confirmation.json"
        if at<plan["release"] or final.exists():
            return plan,read(final)
        research = read(root/"research.json")
        with closing(open_readonly(source)) as db:
            db.execute("BEGIN")
            result = {r:evaluate_role(db,r,plan,research[r]) for r in ROLES}
        atomic(final,result)
        return plan,result
