"""Reconcile earlier reported returns against executed prices and weights."""
import math
from .audit22 import inputs,ROOT as PRIOR
from .confirm19 import read

ROOT = PRIOR.parent/"phase23"


def passive(bars,weight,fee=.001,friction=.0005):
    allocation = weight/len(bars)
    cash = 1-weight
    for b in bars.values():
        units = allocation/(b.open.iloc[0]*(1+fee)*(1+friction))
        cash += units*b.close.iloc[-1]*(1-fee)*(1-friction)
    return float(cash-1)


def reconcile():
    _,detail,_,lo,hi,trades = inputs()
    ref = read(PRIOR/"report.json")
    if (lo,hi)!=(ref["start"],ref["end"]):
        raise ValueError("Mismatched reference window")
    expected = {k:passive(detail,w) for k,w in dict(hold=1,hold80=.8,hold45=.45,cash=0).items()}
    def compound(fraction):
        return sum(math.prod(1+fraction*x for x in trades[trades.symbol==s].net)
                   for s in detail)/len(detail)-1
    expected["original"] = compound(.45)
    expected["mix"] = .5*ref["rows"]["trend"]["net"]+.3*compound(1)
    errors = {k:abs(ref["rows"][k]["net"]-v) for k,v in expected.items()}
    if not all(v<1e-10 for v in errors.values()):
        raise ValueError("Reference accounting changed")
    return errors
