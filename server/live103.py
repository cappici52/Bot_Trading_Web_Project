"""Read-only decisions attached to daily shadow plans before confirmation."""
import json
import logging

from .live100 import candles
from .phase103 import DAY, KEY, ROOT, RULE, summarize, decide
from .signals98 import state


def completed(db,symbol,cut):
    rows=[]
    for (data,) in db.execute("SELECT data FROM samples WHERE k=? AND stage='closed' AND cut<? ORDER BY cut",
                              (symbol+"/"+KEY,cut)):
        p=json.loads(data)
        if (not p["late"] and p.get("gate103",{}).get("version")==RULE["version"]
                and p["result"]["end"]<=cut):
            rows.append(p)
    return rows


def evaluate(worker,symbol,cut,closed):
    engine=worker.engine
    bars=candles(engine.book,symbol,"1d",cut,21)
    btc=candles(engine.book,"BTCUSDT","1h",cut,25)
    bar=bars[-1]
    at,buy=engine.daily_buy.get(symbol,(None,None))
    return decide(state(btc),[b.volume for b in bars],buy if at==bar.time else None,
                  bar.high,bar.low,bar.close,[p["result"]["net"] for p in closed])


def stamp(worker,plan):
    s,cut=plan["symbol"],plan["cut"]
    try:
        d=evaluate(worker,s,cut,completed(worker.db,s,cut))
        plan["gate103"]=dict(d,version=RULE["version"])
    except Exception:
        logging.exception("Phase 103 unavailable for %s",s)


def history():
    try:
        data=json.loads((ROOT/"report.json").read_text(encoding="utf8"))
        if data["rule"]==RULE:
            return data["symbols"]
    except (OSError,ValueError,KeyError,TypeError):
        pass
    return {}


def snapshot(workers,now):
    cut=now//DAY*DAY
    result={}
    for w in workers:
        for s in w.symbols:
            rows=completed(w.db,s,now)
            base=[p["result"] for p in rows]
            kept=[p["result"] for p in rows if p["gate103"]["allowed"]]
            gate=dict(allowed=False,reasons=["missing"])
            q=w.engine.quote(s,now)
            if (not w.failed and not w.engine.halted and 0<=now-w.at<5000 and w.eligible(q,s,now)):
                try:
                    gate=evaluate(w,s,cut,[p for p in rows if p["result"]["end"]<=cut])
                except (ValueError,KeyError,AttributeError):
                    pass
            result[s]=dict(gate=gate,base=summarize(base),kept=summarize(kept))
    return dict(cut=cut,at=now,symbols=result)
