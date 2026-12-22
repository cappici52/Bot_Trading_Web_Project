"""Closed-bar setup analysis. Data here can describe a setup, never a fill."""
from contextlib import closing

import httpx
import numpy as np

from .engine import now_ms
from .horizon_history import archive, frame, request, sync, sample_count
from .horizon_models import features
from .horizons import STYLES, SYMBOLS


def analyze(bars, btc, style):
    row = features(bars,btc,style).iloc[-1]
    if not np.isfinite(row).all():
        return None
    close = bars.close.iloc[-1]
    return dict(inputs=row.tolist(),trend=float(row.trend),ema=float(row.ema),rsi=float(row.rsi*100),
                momentum=float(row.r3),volume=float(row.volume),atr=float(row.atr),
                support=float(close/(1+row.support)),resistance=float(close*(1+row.resistance)),
                volatility=float(row.vol))


def refresh(root, previous, at=None):
    at = now_ms() if at is None else at
    work = [r for r,s in STYLES.items() if previous.get(r,{}).get("end")!=at//s.step*s.step]
    if not work:
        return previous
    current = previous.copy()
    with closing(archive(root)) as db, httpx.Client(timeout=10) as client:
        venue = min(at,int(request(db,client,"time")["serverTime"]))
        for role in reversed(work):
            style = STYLES[role]
            end = venue//style.step*style.step
            count = 120 if role=="F" else sample_count(style)
            sync(db,client,style,end,count)
            bars = [frame(db,s,style,end,count) for s in SYMBOLS]
            current[role] = dict(end=end,rows={s:analyze(b,bars[0],style) for s,b in zip(SYMBOLS,bars)})
    return current


def signal(scan, role, symbol, at, depth=None):
    context = {}
    for key,style in STYLES.items():
        snap = scan.get(key)
        if snap and snap["end"]==at//style.step*style.step:
            item = snap["rows"].get(symbol)
            if item:
                context[key] = item
    if role not in context or "F" not in context:
        return None
    row = context[role]
    if role=="F":
        return dict(action="BUY",reason="passive",score=None,context={},regime="passive")
    # Each role uses its paired higher timeframe plus the broader closed trends.
    relevant = [key for key in STYLES if key>=role]
    if any(key not in context for key in relevant):
        return None
    votes = {key:context[key]["ema"]>0 for key in relevant}
    depth_ok = depth is None or depth["imbalance"]>=0
    points = sum([row["trend"]>0,row["ema"]>0,45<=row["rsi"]<=75,
                  row["momentum"]>0,row["volume"]>=.8,sum(votes.values())>=len(votes)/2])
    score = round(100*points/6)
    regime = "up" if row["trend"]>.001 else "down" if row["trend"]<-.001 else "range"
    if row["ema"]<0 and row["momentum"]<0:
        action,reason = "SELL","reversal"
    elif role in "AB" and not depth_ok:
        action,reason = "HOLD","depth"
    elif points>=5 and row["trend"]>0 and row["ema"]>0 and row["rsi"]<=75:
        action,reason = "BUY","aligned"
    else:
        action,reason = "HOLD","mixed"
    return dict(action=action,reason=reason,score=score,regime=regime,context=votes,
                depth=depth and depth["imbalance"],support=row["support"],resistance=row["resistance"],
                rsi=row["rsi"],atr=row["atr"])
