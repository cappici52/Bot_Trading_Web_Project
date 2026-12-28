"""Replay the phase 87 cost gate. Cache only local plan inputs and reconciliation outcomes."""
import json
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from . import phase87
from .entries87 import accepts
from .meta_history import atomic, execution_lock
from .archive61 import SYMBOLS, load, verify_cutoff
from .replay86 import WINDOWS, MINUTE, STEP, window, contexts, follow, candidate

ROOT = phase87.ROOT.parent/"phase88"
RULES = ("base","fixed","resistance","split","even","atr","trend")
DATES = {**WINDOWS,"extra":["2024-08-01","2025-04-01"]}
PLAN = dict(version=1,prior=phase87.PLAN,dates=DATES,rules=list(RULES),
    exits="Original, fixed TP2, frozen resistance (TP2 if not above buy), thirds at TP1/2/3, "
          "net breakeven after TP1 then TP3, peak minus 2x latest closed 15m ATR14 after TP1, "
          "or next minute open after completed 15m SMA5 <= SMA14. All retain SL and timeout.",
    selection="Maximize minimum stressed USDT total over two original windows among alternatives, "
              "ties in declared order. Lock before evaluating the additional eight months.",
    gates="Require >=100 matched extra closes, positive net and stress in both extra halves, "
          "positive paired 30-day stressed lower bounds over cash and original (20000 draws, "
          ".05/12). Common exclusion of pending plans. Research only.")


def collect(frame,btc,start,end):
    frame = window(frame,start,end)
    prices = frame.loc[start:end-1,["open","high","low","close"]].to_numpy()
    scans = {t:dict(**candidate(c,t),atr=c["atr"],resistance=c["resistance"])
             for t,c in contexts(frame,window(btc,start,end),start,end)}
    free = start
    entries = []
    slots = 0
    for t,p in scans.items():
        if t<free or not p["possible"]:
            continue
        slots += 1
        until,state,_ = follow(p,scans,prices,start,end)
        free = max(until+MINUTE if state in ("cancel","expired") else until,t+STEP)
        filled = []
        def gate(at,price,scan):
            if not accepts("cost",p,scan,price,None):
                return False
            filled.append(at)
            return True
        _,status,result = follow(p,scans,prices,start,end,entry_test=gate)
        if filled:
            entries.append(dict(at=filled[0],plan=p,status=status,result=result))
    return dict(start=start,end=end,slots=slots,entries=entries)


def prepare(symbol):
    frame = load(symbol)
    btc = frame if symbol=="BTCUSDT" else load("BTCUSDT")
    for key,dates in DATES.items():
        path = ROOT/f"{symbol}-{key}.json"
        if not path.exists():
            print(symbol,key,flush=True)
            times = [int(pd.Timestamp(d,tz="UTC").timestamp()*1000) for d in dates]
            panel = collect(frame,btc,*times)
            atomic(path,dict(protocol=PLAN,symbol=symbol,key=key,panel=panel))


def register():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"inputs"):
        path = ROOT/"protocol.json"
        if not path.exists():
            atomic(path,PLAN)
        if json.loads(path.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Phase 88 protocol changed")
        with ProcessPoolExecutor(max_workers=3) as pool:
            list(pool.map(prepare,SYMBOLS))


def read(symbol,key):
    data = json.loads((ROOT/f"{symbol}-{key}.json").read_text(encoding="utf8"))
    if data["protocol"]!=PLAN or data["symbol"]!=symbol or data["key"]!=key:
        raise ValueError("Mismatched Phase 88 inputs")
    return data["panel"]


if __name__=="__main__":
    register()
