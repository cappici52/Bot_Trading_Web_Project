"""Historical early re-entry test after an actual transition to cash."""
import math
import numpy as np

from .risk52 import drawdown, episodes, limit
from .rules46 import HOUR, PROTOCOL
from .rules50 import simulate
from .score51 import lower

MODES = ("base","price","confirmed")
DESIGN = dict(version=1,modes=MODES,first=.10,second=.20,waitDays=1,attempts=1,
              trigger="close above 24h SMA and prior day close",
              confirmation="24h volume above prior six-day average and latest hourly buy flow positive",
              exit="close at or below 24h SMA, one attempt per downtrend",
              test="confirmed vs scaled Phase 52. Require 90% coverage, 30 completed early windows, "
                   "positive and superior net at both costs, no worse DD, positive paired lower bound.")


def features(frame,t):
    # Close of the 10:00 bar is available at 11:00, one hour before the noon open.
    last = t-2*HOUR
    block = frame.loc[last-167*HOUR:last]
    if len(block)!=168 or not (np.diff(block.index)==HOUR).all():
        raise ValueError("Incomplete signal history")
    close = float(block.close.iloc[-1])
    prior = float(block.volume.iloc[:-24].sum())/6
    recent = float(block.volume.iloc[-24:].sum())
    return dict(close=close,above=close>float(block.close.iloc[-24:].mean()),
                rising=close>float(block.close.iloc[-25]),volumeOK=recent>prior>0)


class Reentry:
    def __init__(self,mode):
        if mode not in MODES:
            raise ValueError(mode)
        self.mode = mode
        self.last = -2
        self.phase = "idle"
        self.actions = {}

    def __call__(self,i,row,goal,held):
        if i!=self.last+1:
            self.phase = "idle"
        self.last = i
        if goal>0 or self.mode=="base":
            self.phase = "idle"
            return goal
        if self.phase=="idle" and held:
            self.phase = "waiting"
            self.actions[i] = "sold"
            return 0.
        if self.phase=="waiting":
            confirmed = row["volumeOK"] and row["buying"]
            if row["above"] and row["rising"] and (self.mode=="price" or confirmed):
                if min(DESIGN["first"],limit(row))<.05:
                    return 0.
                self.phase = "first"
                self.anchor = row["close"]
                self.actions[i] = "enter"
        elif self.phase in ("first","second"):
            if not row["above"]:
                self.phase = "done"
                self.actions[i] = "stop"
            elif self.phase=="first" and row["close"]>self.anchor:
                self.phase = "second"
                self.actions[i] = "raise"
        return DESIGN.get(self.phase,0.)


def simulate_mode(rows,mode,fee):
    policy = Reentry(mode)
    series,stats = simulate(rows,fee,target_limit=limit,policy=policy)
    return series,stats,policy.actions


def windows(series,actions):
    # Measure only days when the baseline is in cash. Censor gaps and end of data.
    results = []
    current = None
    for i,s in enumerate([*series,None]):
        action = actions.get(i)
        if current is not None and (not s or s["state"]!="down" or action=="stop"):
            current.update(end=i,censored=s is None)
            results.append(current)
            current = None
        if action=="enter":
            current = dict(start=i,raised=False,net=0.)
        if current is not None:
            current["raised"] |= action=="raise"
            current["net"] = (1+current["net"])*(1+s["daily"])-1
    return results


def evaluate(rows,mode):
    series,stats,actions = simulate_mode(rows,mode,PROTOCOL["cost"])
    stats["stress"] = simulate_mode(rows,mode,PROTOCOL["stress"])[1]["net"]
    stats.update(drawdown(series))
    stats["without"] = episodes(series)["without"]
    events = windows(series,actions)
    closed = [e["net"] for e in events if not e["censored"]]
    stats.update(events=events,closed=len(closed),losses=sum(r<0 for r in closed),
                 mean=float(np.mean(closed)) if closed else None,
                 raised=sum(e["raised"] for e in events),
                 worst=min(closed,default=None))
    return stats,np.array([s["daily"] if s else np.nan for s in series])


def failures(base,rule,coverage):
    errors = []
    if coverage<.9:
        errors.append("coverage")
    if rule["closed"]<30:
        errors.append("count")
    for key in ("net","stress"):
        if rule[key]<=max(0,base[key]):
            errors.append(key)
    if rule["dd"]<base["dd"]:
        errors.append("dd")
    if rule["lower"] is None or rule["lower"]<=0:
        errors.append("bound")
    return errors


def compare(rows):
    n = sum(x is not None for x in rows)
    if not n:
        raise ValueError("No paired dates")
    base,ref = evaluate(rows,"base")
    methods = dict(base=base)
    for mode in MODES[1:]:
        stats,daily = evaluate(rows,mode)
        if not math.isclose(float(np.nanprod(1+daily)-1),stats["net"],abs_tol=1e-9):
            raise ValueError("Unreconciled returns")
        stats["lower"] = lower(daily-ref)
        stats["failures"] = failures(base,stats,n/len(rows))
        methods[mode] = stats
    return dict(n=n,total=len(rows),methods=methods)
