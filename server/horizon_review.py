"""Frozen checkpoints and prospective forecasts. No access to order submission."""
import json
import sqlite3
from contextlib import closing

import numpy as np

from .engine import now_ms
from .horizon_history import archive, frame
from .horizon_models import labels, train
from .horizon_report import performance
from .horizons import DAY, STYLES, SYMBOLS
from .strategy_forward import open_readonly

DAYS = (7,14,30,60,90)
ROUNDS = (30,50,100,200)


def checkpoints(root):
    with closing(sqlite3.connect(root/"reviews.sqlite3")) as db, closing(open_readonly(root/"feed.sqlite3")) as desk:
        db.execute("CREATE TABLE IF NOT EXISTS milestones(role TEXT,name TEXT,at INTEGER,stats TEXT,PRIMARY KEY(role,name))")
        started = desk.execute("SELECT max(started) FROM trial").fetchone()[0]
        if not started:
            return {}
        for role in STYLES:
            saved = {k for k, in db.execute("SELECT name FROM milestones WHERE role=?",(role,))}
            with closing(open_readonly(root/f"{role}.sqlite3")) as book:
                fills = book.execute("SELECT *,received_at AS at FROM paper_fills ORDER BY id").fetchall()
            from .forward_review import closed_rounds
            closed = closed_rounds(fills)
            due = {f"D{n}":started+n*DAY for n in DAYS}
            due.update({f"T{n}":closed[n-1]["at"] for n in ROUNDS if len(closed)>=n})
            for key,at in due.items():
                if key in saved:
                    continue
                first = desk.execute("SELECT at FROM marks WHERE role=? AND at>=? ORDER BY minute LIMIT 1",
                                     (role,at)).fetchone()
                if first:
                    marks = desk.execute("SELECT at,equity FROM marks WHERE role=? AND at<=? ORDER BY minute",
                                         (role,first[0])).fetchall()
                    stats = performance(marks,[f for f in fills if f["at"]<=first[0]],first[0])
                    stats.update(net=marks[-1][1]-10000,at=first[0])
                    with db:
                        db.execute("INSERT OR IGNORE INTO milestones VALUES(?,?,?,?)",
                                   (role,key,first[0],json.dumps(stats,allow_nan=False)))
        result = {r:{} for r in STYLES}
        for role,key,raw in db.execute("SELECT role,name,stats FROM milestones"):
            result[role][key] = json.loads(raw)
        return result


def predict(model, family, inputs):
    from lightgbm import Booster
    x = np.asarray(inputs)
    z = (x-model["mean"])/model["scale"]
    weights,bias = model["logistic"]
    linear = z@weights+bias
    raw = Booster(model_str=model["tree"]).predict(x,raw_score=True,num_threads=1)
    probabilities = []
    for logits,([coef],intercept) in zip((linear,raw),model["calibration"]):
        probabilities.append(1/(1+np.exp(-np.clip(coef*logits+intercept,-50,50))))
    results = dict(logistic=probabilities[0],lightgbm=probabilities[1],ensemble=np.mean(probabilities,axis=0))
    return results[family],z.mean(axis=0)


def monitor_models(root, scan):
    results = {}
    with closing(archive(root)) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS forecasts(role TEXT, version INTEGER, symbol TEXT, boundary INTEGER,
                made INTEGER, probability REAL, outcome REAL, PRIMARY KEY(role,version,symbol,boundary));
            CREATE TABLE IF NOT EXISTS shifts(role TEXT, version INTEGER, boundary INTEGER, z TEXT,
                PRIMARY KEY(role,version,boundary));
        """)
        for role,style in list(STYLES.items())[:-1]:
            snap = scan.get(role)
            if not snap:
                continue
            end = snap["end"]
            # Wait for the full barrier path. First entry open is strictly AFTER forecast creation.
            pending = db.execute("SELECT DISTINCT symbol,boundary FROM forecasts WHERE role=? AND outcome IS NULL "
                                 "AND boundary<=? LIMIT 200",(role,end-(style.bars+2)*style.step)).fetchall()
            for s,t in pending:
                try:
                    candles = frame(db,s,style,t+(style.bars+2)*style.step,style.bars+2)
                except ValueError:
                    continue
                with db:
                    db.execute("UPDATE forecasts SET outcome=? WHERE role=? AND symbol=? AND boundary=?",
                               (float(labels(candles,style)[0]),role,s,t))
            # Run the two most recent frozen models in parallel, including rejected research candidates.
            versions = sorted((root/role).glob("[0-9]*.json"),reverse=True)[:2]
            results[role] = []
            for path in versions:
                doc = json.loads(path.read_text(encoding="utf8"))
                report = doc["report"]
                version = report["version"]
                args = (role,version,end)
                if (report["end"]<end and all(snap["rows"].get(s) for s in SYMBOLS)
                        and not db.execute("SELECT 1 FROM shifts WHERE role=? AND version=? AND boundary=?",args).fetchone()):
                    inputs = [snap["rows"][s]["inputs"] for s in SYMBOLS]
                    probs,z = predict(doc["model"],report["family"],inputs)
                    made = now_ms()
                    if end<=made<end+style.step:
                        with db:
                            db.execute("INSERT OR IGNORE INTO shifts VALUES(?,?,?,?)",(*args,json.dumps(z.tolist())))
                            db.executemany("INSERT OR IGNORE INTO forecasts VALUES(?,?,?,?,?,?,NULL)",
                                           [(role,version,s,end,made,float(p)) for s,p in zip(SYMBOLS,probs)])
                shifts = [json.loads(r[0]) for r in db.execute(
                    "SELECT z FROM shifts WHERE role=? AND version=? ORDER BY boundary DESC LIMIT 100",(role,version))]
                drift = float(np.abs(np.mean(shifts,axis=0)).max()) if len(shifts)>=30 else None
                n,brier,win = db.execute("SELECT count(*),avg((probability-(outcome>0))*(probability-(outcome>0))),"
                    "avg(outcome>0) FROM forecasts WHERE role=? AND version=? AND outcome IS NOT NULL",
                    (role,version)).fetchone()
                live = {s:p for s,p in db.execute("SELECT symbol,probability FROM forecasts WHERE role=? "
                    "AND version=? AND boundary=?",args)} if now_ms()<end+style.step else {}
                results[role].append(dict(**report,drift=drift,observations=n,brier=brier,positive=win,
                                          estimates=live,expires=end+style.step))
    return results


def retrain(root, scan):
    if len(scan)==len(STYLES):
        train(root)
        return now_ms()
