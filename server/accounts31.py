"""Conditional registration only. No historical price can place an order."""
from contextlib import closing
import sqlite3
from .study31 import ROOT, RULES, run

GATES = {"count","profit","stress","folds","dd","pf","lower"}


def register(db,d):
    keys = []
    for k in RULES:
        if k not in d["passed"]:
            continue
        checks = [d[panel]["rows"][k]["checks"] for panel in ("dev","repeat")]
        if all(set(c)==GATES and all(v is True for v in c.values()) for c in checks):
            keys.append(k)
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS accounts(rule TEXT PRIMARY KEY,cash REAL NOT NULL)")
        db.executemany("INSERT OR IGNORE INTO accounts VALUES(?,10000.)",[(k,) for k in keys])
    return keys


def report():
    d = run()
    with closing(sqlite3.connect(ROOT/"paper.sqlite")) as db:
        return dict(d,accounts=register(db,d))
