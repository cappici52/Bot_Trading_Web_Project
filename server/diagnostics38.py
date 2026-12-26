"""Historical descriptions only. Future bars here never enter any signal."""
import numpy as np
from .contract38 import HOUR


def describe(data, trades):
    groups = {}
    after = {h:[] for h in (1,6,24)}
    for t in trades:
        row = groups.setdefault(t["reason"], dict(count=0, net=0., cost=0., erased=0))
        row["count"] += 1
        row["net"] += t["net"]
        row["cost"] += t["costs"]
        row["erased"] += int(t["net"] <= 0 < t["net"]+t["costs"])
        if t["reason"] == "reversal":
            x = data[t["symbol"]][0]
            i = t["i"]
            for h, values in after.items():
                if i+h < len(x) and x.index[i+h]-x.index[i] == h*HOUR:
                    values.append(x.open.iloc[i+h]/t["price"]-1)
    return dict(reasons=groups,
                best=float(np.mean([t["best"] for t in trades])) if trades else None,
                worst=float(np.mean([t["worst"] for t in trades])) if trades else None,
                after={h:dict(count=len(v), higher=sum(int(x>0) for x in v),
                              mean=float(np.mean(v)) if v else None) for h,v in after.items()})
