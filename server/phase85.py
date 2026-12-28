"""Historical selection test, paired at decision time. No live feed or order path."""
import json

import pandas as pd

from . import archive61, archive81, archive85, phase79, phase81
from .archive85 import ROOT, register
from .exits73 import DAY, MINUTE
from .features79 import features, score
from .phase73 import atomic, execution_lock
from .phase74 import POLICY, regime
from .selection85 import compare, slots
from .walk80 import train_at


def decisions(frame,symbol,btc,start,end,models,fixed):
    for stamp in slots(frame,start,end):
        t = int(stamp)
        state = regime(btc,t)["state"]
        if state=="missing":
            raise ValueError("Missing BTC regime")
        weight,rule = POLICY[state]
        if not weight:
            continue
        values = features(frame,btc,t)
        if values is None:
            raise ValueError("Missing pre-decision features")
        month = pd.Timestamp(t,unit="ms",tz="UTC").strftime("%Y-%m")
        walk = models[month]
        event = (t,symbol,weight,rule)
        yield "original",event
        if score(fixed,values)>=fixed["cut"]:
            yield "fixed",event
        if score(walk,values)>=walk["cut"]:
            yield "walk",event


def panel(key,symbols,btc,source):
    first,end = map(archive81.timestamp,archive81.WINDOWS[key])
    start = first+2*DAY
    history,fixed,_ = source
    models = {m.strftime("%Y-%m"):train_at(history,int(m.timestamp()*1000))[0]
              for m in archive81.months(key)}
    events = {k:[] for k in phase81.METHODS}
    matrix,warmup = {},{}
    for symbol in symbols:
        frame = archive81.load(key,symbol)
        if not frame.index.equals(pd.RangeIndex(first,end,MINUTE)):
            raise ValueError("Incomplete panel, no substitutions: "+symbol)
        matrix[symbol] = frame.loc[start:,["open","high","low","close"]].to_numpy()
        warmup[symbol] = frame.loc[start-1442*MINUTE:start-1,"close"].to_numpy()
        for method,event in decisions(frame,symbol,btc,start,end,models,fixed):
            events[method].append(event)
    results = {k:compare(matrix,sorted(v),start,(end-start)//DAY,warmup) for k,v in events.items()}
    return dict(start=start,end=end,symbols=symbols,results=results)


def run():
    protocol = register()
    with execution_lock(ROOT/"study"):
        path = ROOT/"report.json"
        if not path.exists():
            source = phase81.source_models(json.loads((phase79.ROOT/"report.json").read_text(encoding="utf8")))
            btc = archive61.load("BTCUSDT")
            panels = {}
            for group in ("original","extension"):
                panels[group] = {}
                for key,symbols in protocol[group].items():
                    print(group,key,flush=True)
                    panels[group][key] = panel(key,symbols,btc,source)
            atomic(path,dict(protocol=protocol,panels=panels))
        data = json.loads(path.read_text(encoding="utf8"))
        if data["protocol"]!=protocol:
            raise ValueError("Protocol mismatch")
        for group in ("original","extension"):
            for key,symbols in protocol[group].items():
                p = data["panels"][group][key]
                if p["symbols"]!=symbols or set(p["results"])!=set(phase81.METHODS):
                    raise ValueError("Unexpected paired panel")
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study85.json",data)
        return data


if __name__=="__main__":
    for group,panels in run()["panels"].items():
        for key,p in panels.items():
            for k,r in p["results"].items():
                print(group,key,k,r["n"],round(r["difference"],2),r["failed"])
