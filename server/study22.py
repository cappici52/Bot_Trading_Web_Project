"""Predefined comparisons on the Phase 21 hourly development window only."""
import numpy as np
import pandas as pd

from .audit22 import inputs,ROOT,audit,HOUR,STEP
from .capture22 import capture
from .confirm22 import confirmed
from .core22 import holdings
from .meta_history import atomic
from .portfolio22 import portfolio,mix
from .regime22 import regimes
from .replay21 import replay
from .robust22 import breadth,daily,robustness
from .runtime import execution_lock
from .trail22 import dynamic


def summary(path,count,state,benchmark):
    wealth = np.r_[1.,path.net.to_numpy()]
    last = path.iloc[-1]
    returns = np.expm1(daily(path))
    return dict(n=count,net=float(last.net-1),stress=float(last.stress-1),
                gross=float(last.gross-1),drag=float(last.gross-last.net),
                dd=float((1-wealth/np.maximum.accumulate(wealth)).max()),
                sharpe=float(returns.mean()/returns.std()*np.sqrt(365)) if returns.std()>0 else None,
                **robustness(path,state,benchmark))


def build(root=ROOT):
    with execution_lock(root/"research"):
        markets,detail,tables,lo,hi,base = inputs()
        states = {s:regimes(b) for s,b in markets.items()}
        index = next(iter(detail.values())).index
        market = breadth(states,index)
        missed = {s:capture(base[base.symbol==s],b) for s,b in detail.items()}
        for s,x in tables.items():
            x["confirmed"] = confirmed(markets[s],x,states[s])
        checked = replay(tables,detail,"D","confirmed_run",lo,hi)
        def trail(key):
            return pd.concat([dynamic(s,b,tables[s][key].eq(True),states[s]) for s,b in detail.items()])
        def core(trend):
            return pd.concat([holdings(s,b,states[s] if trend else None) for s,b in detail.items()])
        passive,trend,adaptive,combined = core(False),core(True),trail("retest"),trail("confirmed")
        paths,counts = {},{}
        for name,t,weight in [("cash",base.iloc[:0],0),("hold",passive,1),("hold80",passive,.8),
                              ("hold45",passive,.45),("original",base,.45),("confirmed",checked,.45),
                              ("adaptive",adaptive,.45),("combined",combined,.45),("trend",trend,1)]:
            paths[name] = portfolio(detail,t,weight)
            counts[name] = len(t)
        for name,t in [("mix",base),("mixNew",combined)]:
            paths[name] = mix(paths["trend"],portfolio(detail,t))
            counts[name] = len(t)+len(trend)
        rows = {k:summary(p,counts[k],market,paths["hold80"]) for k,p in paths.items()}
        for name,t in [("original",base),("confirmed",checked),("adaptive",adaptive),("combined",combined)]:
            rows[name]["entries"] = t.groupby("symbol").size().to_dict()
        # Weekly points are display-only. Metrics use every available close.
        chart = pd.DataFrame({k:v.net for k,v in paths.items()},index=index)
        chart = chart.groupby(index//(7*24*HOUR)).tail(1)
        result = dict(start=lo,end=hi,missing=int((hi-lo)//STEP-len(index)),audit=audit(base,detail),
                      missed=missed,rows=rows,chart=chart.rename_axis("at").reset_index().to_dict("records"))
        atomic(root/"report.json",result)
        for k,v in rows.items():
            print(k,v["n"],round(v["net"]*100,2),round(v["dd"]*100,2),flush=True)


if __name__=="__main__":
    build()
