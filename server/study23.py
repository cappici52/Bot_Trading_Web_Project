"""Fixed-policy walk-forward study on closed, aligned hourly observations."""
import numpy as np
import pandas as pd

from .audit23 import ROOT,reconcile
from .budget23 import BUDGETS,allocate,tactical
from .crash23 import regime
from .history23 import START,END,HOUR,history
from .horizons import DAY
from .meta_history import atomic
from .rebalance23 import simulate
from .regime23 import segments
from .runtime import execution_lock
from .strength23 import strength
from .vol23 import limit


def decisions(c):
    parts = []
    for _,bars in segments(c):
        x = regime(bars)
        equal = pd.DataFrame(1/3,index=x.index,columns=c.columns)
        sat = tactical(bars)
        raw = allocate(x["mode"],strength(bars),sat)
        target,sigma,scale = limit(bars,raw)
        x["risk"],x["scale"] = sigma,scale
        for k,w in [("equal",allocate(x["mode"],equal,sat)),("rank",raw),("adaptive",target)]:
            x = x.join(w.add_prefix(k))
        parts.append(x)
    # No signal can affect its own candle. A missing predecessor forces cash.
    signals = pd.concat(parts)
    signals.index += HOUR
    signals = signals.reindex(c.index)
    signals["mode"] = signals["mode"].fillna("unknown")
    return signals


def risk(x):
    nav = np.r_[1.,x.net.to_numpy()]
    dd = float((1-nav/np.maximum.accumulate(nav)).max())
    days = np.r_[1.,x.net.groupby(x.index//DAY).last().to_numpy()]
    r = np.diff(days)/days[:-1]
    return dd,float(r.mean()/r.std()*np.sqrt(365)) if r.std()>0 else None,r


def monte(r,b):
    # Same resampled weeks for both series, no synthetic prices.
    n = len(r)//7
    if n<8:
        return None
    rng = np.random.default_rng(2309)
    indices = rng.integers(n,size=(10000,n))
    def draw(v):
        blocks = np.log1p(v[:n*7]).reshape(n,7).sum(axis=1)
        return blocks[indices].sum(axis=1)
    a,bench = draw(r),draw(b)
    return dict(loss=float(np.mean(a<=0)),beat=float(np.mean(a>bench)),
                p5=float(np.expm1(np.quantile(a,.05))),p95=float(np.expm1(np.quantile(a,.95))))


def evaluate(o,c,start,end):
    signal = decisions(c).loc[start:end-1]
    o,c = o.loc[start:end-1],c.loc[start:end-1]
    mode = signal["mode"]
    paths,rows = {},{}
    flat = pd.DataFrame(1/3,index=c.index,columns=c.columns)
    startdate = pd.Timestamp(start,unit="ms",tz="UTC")
    boundaries = [start]
    while boundaries[-1]<end:
        startdate += pd.DateOffset(months=4)
        boundaries.append(min(end,int(startdate.timestamp()*1000)))
    for k in ("hold","hold80","cash","equal","rank","unbanded","adaptive"):
        static = k in ("hold","hold80","cash")
        if static:
            w = flat*dict(hold=1.,hold80=.8,cash=0.)[k]
        else:
            prefix = "adaptive" if k=="unbanded" else k
            w = signal[[prefix+s for s in c]].fillna(0.).set_axis(c.columns,axis=1)
        if k=="adaptive":
            targets = w
        args = dict(hold=static,band=k!="unbanded")
        p = simulate(o,c,w,mode,**args)
        stress = simulate(o,c,w,mode,.0015,.001,**args)
        paths[k] = p.net
        dd,sharpe,r = risk(p)
        if k=="hold":
            base_dd,base_sharpe,b = dd,sharpe,r
        upside = float(r[b>0].sum()/b[b>0].sum()) if (b>0).any() else None
        relief = 1-dd/base_dd if base_dd else None
        periods = []
        nav = 1.
        for a,z in zip(boundaries,boundaries[1:]):
            close = float(p.net.loc[a:z-1].iloc[-1])
            periods.append(close/nav-1)
            nav = close
        stressed = float(stress.net.iloc[-1]-1)
        checks = dict(capture=upside is not None and upside>=.7,
                      drawdown=relief is not None and relief>=.30,
                      sharpe=sharpe is not None and base_sharpe is not None and sharpe>base_sharpe,
                      cost=stressed>0 and nav>1)
        moves = np.diff(np.log(np.r_[1.,p.net.to_numpy()]))
        states = {s:dict(hours=int((mode==s).sum()),net=float(np.expm1(moves[mode.eq(s)].sum())))
                  for s in BUDGETS}
        rows[k] = dict(net=nav-1,dd=dd,stress=stressed,sharpe=sharpe,turnover=float(p.turnover.sum()),
                       paid=float(p.paid.sum()),exposure=float(p.exposure.mean()),upside=upside,relief=relief,
                       checks=checks,periods=periods,mc=monte(r,b),states=states)
    chart = pd.DataFrame(paths)
    chart = chart.groupby(chart.index//(DAY*7)).tail(1)
    examples = []
    for key in BUDGETS:
        matches = signal[mode==key]
        if matches.empty:
            continue
        at = int(matches.index[-1])
        x = matches.iloc[-1]
        weights = {s:float(targets.loc[at,s]) for s in c.columns}
        examples.append(dict(at=at,state=key,weights=weights,cash=1-sum(weights.values()),
                             up=int(x.up) if pd.notna(x.up) else None,down=int(x.down) if pd.notna(x.down) else None,
                             shock=bool(x.shock) if pd.notna(x.shock) else False,
                             scale=float(x.scale) if pd.notna(x.scale) else None))
    return dict(start=start,end=end,missing=int((end-start)//HOUR-len(c)),rows=rows,examples=examples,
                boundaries=boundaries,chart=chart.rename_axis("at").reset_index().to_dict("records"))


def build():
    with execution_lock(ROOT/"study"):
        errors = reconcile()
        results = evaluate(*history(),START,END)
        atomic(ROOT/"study.json",dict(**results,audit=errors))
        for k,v in results["rows"].items():
            print(k,v["net"],v["dd"],v["checks"])


if __name__=="__main__":
    build()
