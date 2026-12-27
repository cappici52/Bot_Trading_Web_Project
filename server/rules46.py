"""Phase 46 v1. BTC spot replay only, no execution inputs or orders."""
import math
import numpy as np

HOUR = 3600000
DAY = HOUR*24
DAYS = 180
PROTOCOL = dict(version=1, symbol="BTCUSDT", days=DAYS, entryUTC=12, gapHours=1,
                trendHours=168, volatilityHours=24, pressureHours=1, cost=.0015,
                stress=.00225, block=7, draws=5000, minCoverage=.9, minTrades=50,
                rule="positive trend AND (calm OR net aggressive buying)")


def signal(closes, flow):
    """169 consecutive hourly closes, final one at 11:00 UTC. Flow in USDT."""
    x = np.asarray(closes, dtype=float)
    if (x.shape != (169,) or not np.isfinite(x).all() or min(x) <= 0
            or not math.isfinite(flow)):
        raise ValueError("Invalid history")
    moves = np.diff(np.log(x))
    up = bool(x[-1] > x[0])
    calm = bool(np.mean(moves[-24:]**2) <= np.mean(moves**2))
    return dict(trend=up, calm=calm, buying=flow>0, combined=up and (calm or flow>0))


def trial(bars, pressure, t):
    # Bar keys are open timestamps. Last signal bar opens at 10 and closes at 11.
    try:
        closes = [bars[h][1] for h in range(t-170*HOUR,t-HOUR,HOUR)]
        flags = signal(closes, pressure[t-2*HOUR])
        a, b = bars[t][0], bars[t+DAY][0]
        if not (0 < a < math.inf and 0 < b < math.inf):
            return None
        return dict(**flags, gross=b/a-1, all=True, cash=False)
    except (KeyError, ValueError):
        return None


def summary(rows):
    valid = [r for r in rows if r is not None]
    n = len(valid)
    out = dict(n=n,total=len(rows),strategies={},regimes=[],ci=None,trendCI=None)
    if not n:
        return out
    gross = np.array([r["gross"] for r in valid])
    def net(cost):
        return (1+gross)*(1-cost)/(1+cost)-1
    base, stress = net(PROTOCOL["cost"]), net(PROTOCOL["stress"])
    for name in ("cash","all","trend","combined"):
        take = np.array([r[name] for r in valid],dtype=bool)
        values = base*take
        curve = np.r_[1.,np.cumprod(1+values)]
        out["strategies"][name] = dict(trades=int(take.sum()), mean=float(values.mean()),
            stress=float((stress*take).mean()), total=float(curve[-1]-1),
            drawdown=float((curve/np.maximum.accumulate(curve)-1).min()),
            win=float((base[take]>0).mean()) if take.any() else None)
    for up in (True,False):
        for calm in (True,False):
            mask = np.array([r["trend"]==up and r["calm"]==calm for r in valid])
            if mask.any():
                keep = np.array([r["combined"] for r in valid])
                out["regimes"].append(dict(up=up, calm=calm, n=int(mask.sum()),
                    trades=int(keep[mask].sum()), base=float(base[mask].mean()),
                    filtered=float((base*keep)[mask].mean())))
    if n >= 50:
        # Resample calendar blocks jointly. A gap stays missing in every strategy.
        block = PROTOCOL["block"]
        starts = np.random.default_rng(46).integers(len(rows),
            size=(PROTOCOL["draws"],math.ceil(len(rows)/block)))
        idx = ((starts[:,:,None]+np.arange(block))%len(rows)).reshape(len(starts),-1)[:,:len(rows)]
        for other, key in (("all","ci"),("trend","trendCI")):
            series = np.full(len(rows),np.nan)
            series[[r is not None for r in rows]] = base*np.array([
                int(r["combined"])-int(r[other]) for r in valid])
            sampled = series[idx]
            means = np.nanmean(sampled[np.isfinite(sampled).any(axis=1)],axis=1)
            out[key] = np.quantile(means,[.025,.975]).tolist()
    return out


def supported(result):
    s = result["strategies"]
    return bool(result["total"] == DAYS and result["n"] >= DAYS*PROTOCOL["minCoverage"]
                and s["combined"]["trades"] >= PROTOCOL["minTrades"]
                and result["ci"][0] > 0 and result["trendCI"][0] > 0
                and s["combined"]["stress"] > max(s[k]["stress"] for k in ("cash","all","trend"))
                and s["combined"]["drawdown"] >= s["all"]["drawdown"])
