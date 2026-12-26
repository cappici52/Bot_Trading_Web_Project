import numpy as np
import pandas as pd
from .catalog28 import DATA
from .confirm19 import read


def analyze(base=DATA):
    result = {}
    prior = read(base/"phase26"/"audit.json")
    if prior:
        frames = []
        for row in prior["rows"]:
            x = pd.read_csv(base/"phase26"/(row["name"]+".csv"))
            if len(x)!=row["n"]:
                raise ValueError("Replay count mismatch")
            if not x.empty:
                frames.append(x)
        if frames:
            d = pd.concat(frames,ignore_index=True)
            if not np.isfinite(d[["gross","net","entry","end"]]).all().all():
                raise ValueError("Invalid audit data")
            def group(key):
                return [dict(label=str(k),n=len(g),wins=int((g.net>0).sum()),
                             avg=float(g.net.mean()),gain=float(g.net.clip(lower=0).sum()),
                             loss=float(-g.net.clip(upper=0).sum()))
                        for k,g in d.groupby(key)]
            result.update(n=len(d),dates=int(d.entry.nunique()),
                          costs=int((abs(d.gross-.003-d.net)>1e-10).sum()),
                          time=int((d.end<=d.entry).sum()),regime=group("regime"),votes=group("votes"))
    report = read(base/"phase27"/"study.json")
    if report:
        result["signals"] = [dict(name=k,dev=v["ic"],held=report["blind"]["ic"][k]["ic"])
                             for k,v in report["dev"]["ic"].items()]
        result["costAudit"] = report["audit"]
    portfolios = read(base/"phase23"/"study.json")
    if portfolios:
        result["states"] = {k:v["states"] for k,v in portfolios["rows"].items() if "states" in v}
    return result
