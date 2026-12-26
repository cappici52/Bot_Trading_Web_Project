"""Read-only study adapters. Only the new summary database is writable."""
import json
import sqlite3
import logging
from contextlib import closing
from .history28 import ROOT, DAY
from .strategy_forward import open_readonly

DATA = ROOT.parent
INDEX = ROOT/"catalog.sqlite"


def metric(label,value,n=None,dd=None,kind="total",scale=1):
    return dict(label=str(label),net=None if value is None else value/scale,n=n,
                dd=None if dd is None else dd/scale,kind=kind)


def sources(base):
    yield 1,base/"paper.sqlite3"
    for i in range(2,7):
        yield i,base/"phase15.sqlite3"
    for f in sorted((base/"phase15.sqlite3.league").glob("?.sqlite3")):
        yield 7,f
    for f in sorted((base/"ml-study").glob("*.json")):
        yield int(f.stem.split("-")[0][5:]) if f.name.startswith("phase") else 8,f
    yield 15,base/"phase15.sqlite3.phase15"/"study.sqlite3"
    if (base/"phase30"/"lab.sqlite").exists():
        yield 30,base/"phase30"/"lab.sqlite"
    yield 16,base/"phase16"/"feed.sqlite3"
    for f in sorted((base/"phase17").glob("report-*.json")):
        yield 17,f
    for p in range(18,28):
        name = {18:"results",19:"research",22:"report",25:"results",26:"results"}.get(p,"study")
        yield p,base/f"phase{p}"/(name+".json")


def ledger(p,db,path):
    if p==1:
        for i,s,raw in db.execute("SELECT id,symbol,report FROM backtest_runs"):
            for r in json.loads(raw)["results"]:
                x = r["final"]
                yield metric(f"{i} · {s} · {r['strategy']}",x["net_return_pct"],len(x["trades"]),
                             x["max_drawdown_pct"],scale=100)
    elif p<=6:
        table = ("setup_observations","setup_forecasts","setup_liquidity","setup_context","setup_evidence")[p-2]
        n = db.execute("SELECT count(*) FROM "+table).fetchone()[0]
        yield metric(table,None,n,kind="records")
    elif p==15:
        capital = json.loads(db.execute("SELECT config FROM protocol").fetchone()[0])["settings"]["usdt_capital"]
        mark = db.execute("SELECT active,passive FROM marks ORDER BY minute DESC LIMIT 1").fetchone()
        if mark:
            for k,value in zip(("active","passive"),mark):
                yield metric(k,value/capital-1,kind="paper")
    elif p==30:
        mark = db.execute("SELECT values_json FROM marks ORDER BY minute DESC LIMIT 1").fetchone()
        if mark:
            for role,value in json.loads(mark[0]).items():
                yield metric(role,value/10000-1,kind="paper")
    elif p==16:
        for role,value in db.execute("SELECT role,equity FROM marks WHERE minute=(SELECT max(minute) FROM marks)"):
            yield metric(role,value/10000-1,kind="paper")
    else:
        x = db.execute("SELECT equity,time FROM paper_equity_points WHERE currency='USDT' ORDER BY time DESC LIMIT 1").fetchone()
        yield metric(path.stem,x[0]/1e8 if x else None,kind="usdt")


def unpack(p,d):
    if p==8:
        if "runs" in d:
            for x in d["runs"]:
                yield metric(x["rule"],x["normal"]["net_pct"],x["normal"]["closed"],scale=100)
        elif "normal" in d:
            for k,x in d["normal"]["summary"].items():
                yield metric(k,x["net_return_pct"],x["trade_count"],scale=100)
        else:
            for x in d["validation"]:
                yield metric(x["family"]+" · "+str(x["threshold"]),x.get("net_return_pct"),x.get("trade_count"),scale=100)
    elif p<=11:
        for k,r in d["rows"].items():
            x = r["normal"]
            yield metric(k,x["net"],x["closed"],x.get("worst"),scale=100)
    elif p<=14:
        for k,x in d["normal"].items():
            if isinstance(x,dict) and "net" in x:
                yield metric(k,x["net"],x.get("batches"),x.get("drawdown"),scale=100)
    elif p==17:
        x = d["result"]
        yield metric(d["role"],x["net"],x["count"],x["dd"],scale=100)
    elif p==18:
        for r in d["rows"]:
            x = r["test"] or {}
            yield metric(" · ".join(str(r[k]) for k in ("role","rule","period","policy")),
                         x.get("net"),x.get("n"),x.get("dd"))
    elif p==19:
        for role,r in d.items():
            yield metric(role,r["costs"]["net"],kind="mean")
    elif p==20:
        for role,r in d.items():
            for k,x in r["scenarios"].items():
                yield metric(role+" · "+k,x["mean"],r["audit"]["n"],kind="mean")
    elif p==21:
        for role,g in d["groups"].items():
            for x in g["rows"]:
                yield metric(role+" · "+x["rule"],x["net"],x["n"],x["dd"])
    elif p in (22,23):
        for k,x in d["rows"].items():
            yield metric(k,x["net"],x.get("n"),x["dd"])
    elif p==24:
        for x in d["rows"]:
            yield metric(f"{x['method']} · {x['start']} · {'held' if x['held'] else 'seen'}",
                         x["net"],x["n"],kind="mean")
    elif p==25:
        for x in d["rows"]:
            yield metric(x["method"]+" · "+x["frame"],x["total"],x["n"],x["dd"])
    elif p==26:
        for k in ("dev","held"):
            for x in d[k]:
                yield metric(k+" · "+x["name"],x["total"],x["n"],x["dd"])
    elif p==27:
        for k in ("dev","blind"):
            for name,x in d[k]["rows"].items():
                yield metric(k+" · "+name,x["total"],x.get("active"),x["dd"])


def collect(base=DATA):
    rows,issues = [],[]
    for p,f in sources(base):
        source = f.relative_to(base).as_posix()
        if not f.is_file():
            issues.append(source)
            continue
        try:
            if f.suffix==".json":
                records = list(unpack(p,json.loads(f.read_bytes())))
            else:
                with closing(open_readonly(f)) as db:
                    records = list(ledger(p,db,f))
            rows.extend(dict(phase=p,source=source,**r) for r in records)
        except (KeyError,ValueError,TypeError,sqlite3.Error,OSError):
            logging.exception("Unavailable %s",source)
            issues.append(source)
    return rows,issues


def persist(rows,path=INDEX):
    path.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(path)) as db,db:
        db.execute("CREATE TABLE IF NOT EXISTS results(phase INTEGER,source TEXT,label TEXT,kind TEXT,net REAL,n INTEGER,dd REAL)")
        db.execute("DELETE FROM results")
        db.executemany("INSERT INTO results VALUES(:phase,:source,:label,:kind,:net,:n,:dd)",rows)
        db.row_factory = sqlite3.Row
        return [dict(r) for r in db.execute("SELECT * FROM results ORDER BY phase,source,label")]
