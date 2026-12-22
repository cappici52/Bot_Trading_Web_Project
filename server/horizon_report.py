"""Minute coverage, live equity and realized round trips for the six accounts."""
from collections import Counter
from contextlib import closing

import numpy as np

from .forward_review import closed_rounds, trade_stats
from .horizons import STYLES, MINUTE, DAY
from .league import outcomes
from .paper.ledger import amount
from .strategy_forward import open_readonly


def performance(marks, fills, at):
    values = np.array([10000.]+[m[1] for m in marks])
    dd = float(100*(1-values/np.maximum.accumulate(values)).max())
    daily = {t//DAY:v for t,v in marks if t//DAY<at//DAY}
    returns = np.asarray([v/daily[d-1]-1 for d,v in daily.items() if d-1 in daily and daily[d-1]>0])
    sharpe = None
    if len(returns)>=7 and returns.std()>1e-12:
        sharpe = float(returns.mean()/returns.std(ddof=1)*np.sqrt(365))
    trades = closed_rounds(fills)
    losses = -sum(t["net_pnl"] for t in trades if t["net_pnl"]<0)
    gains = sum(t["net_pnl"] for t in trades if t["net_pnl"]>0)
    reasons = Counter(f["reason"] for f in fills if (f["pnl"] or 0)<0)
    return dict(**trade_stats(trades),losses=dict(reasons),factor=gains/losses if losses else None,
                dd=dd,sharpe=sharpe,days=len(daily))


def review(root, at):
    result = {}
    with closing(open_readonly(root/"feed.sqlite3")) as desk:
        desk.execute("BEGIN")
        for r in STYLES:
            marks = desk.execute("SELECT at,equity FROM marks WHERE role=? ORDER BY minute",(r,)).fetchall()
            with closing(open_readonly(root/f"{r}.sqlite3")) as db:
                db.execute("BEGIN")
                fills = db.execute("SELECT *,received_at AS at FROM paper_fills WHERE received_at<=? ORDER BY id",(at,)).fetchall()
                stats = outcomes(db)
            result[r] = dict(**performance(marks,fills,at),regimes=stats["regimes"],
                             fees=stats["fees"],slippage=stats["slippage"],marks=len(marks))
    return result


def snapshot(arena, state, at):
    quotes = arena.quotes(at)
    fresh = len(quotes)==3 and 0<=at-state.get("heartbeat",0)<5000
    rows = []
    for role,arm in arena.arms.items():
        stats = state.get("review",{}).get(role)
        equity = arena.equity(role,at) if fresh else None
        plans = [p for (r,_),p in arena.plans.items() if r==role and p and fresh and p["expires"]>at]
        cash = float(amount(arm.paper.account("USDT")["cash"]))
        rows.append(dict(role=role,stats=stats,equity=equity,cash=cash,plans=plans,
                         net=equity-10000 if equity is not None else None,held=len(arm.paper.positions()),
                         blocked=bool(arm.paper.account("USDT")["risk_halted"])))
    rows.sort(key=lambda row:-(row["net"] or 0))
    for row in rows:
        row["rank"] = 1+sum(a["net"]>row["net"] for a in rows) if fresh else None
    coverage = None
    if arena.started:
        total = at//MINUTE-arena.started//MINUTE+1
        count = arena.db.execute("SELECT count(*) FROM marks WHERE role='A'").fetchone()[0]
        coverage = 100*count/total if total>=count>0 else None
    return dict(at=at,started=arena.started,halted=arena.source.halted,fresh=fresh,rows=rows,
                coverage=coverage,workers=state.get("workers",{}),history=state.get("history"),
                models=state.get("models",{}),checks=state.get("checks",{}),paper_only=True)
