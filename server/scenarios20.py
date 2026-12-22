"""Fixed-path cost sensitivity. Rates in bps, spread is full width."""
import numpy as np
from .cost19 import outcome

SCENARIOS = dict(gross=(0,0,0),fees=(10,0,0),tight=(10,1,1),base=(10,4,3),stress=(15,4,8))


def after(gross,fee,width,slip):
    return outcome(gross,fee/10000,(width/2+slip)/10000)


def scenarios(t):
    results = {}
    for name,params in SCENARIOS.items():
        net = after(t.gross.to_numpy(float),*params)
        if name=="base" and not np.allclose(net,t.net,atol=1e-10,rtol=0):
            raise ValueError("Baseline mismatch")
        results[name] = dict(mean=float(net.mean()),win=float((net>0).mean()),
                             flips=int(((t.gross>0)&(net<=0)).sum()),rates=params)
    return results
