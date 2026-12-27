"""Local retrospective diagnostics. No model training or strategy promotion."""
import hashlib
import json
from datetime import datetime, timezone

import numpy as np

from .archive57 import atomic, execution_lock
from .phase56 import compound
from .phase57 import report as prior_report
from .samples58 import ROOT, RAW, ID, WINDOWS, FEATURES, dataset, register, samples, schedule

FILE = ROOT/"results.json"
DATA = ROOT/"samples.json"


def metrics(rows, times, assets):
    returns = np.zeros((len(times), len(assets)))
    stress = np.zeros(len(times))
    index = {t: i for i, t in enumerate(times)}
    for row in rows:
        i = index[row["entry"]]
        returns[i, assets.index(row["symbol"])] = row["y"]["net"]/len(assets)
        stress[i] += row["y"]["stress"]/len(assets)
    weekly = returns.sum(1)
    equity = np.r_[1., np.cumprod(1+weekly)]
    return dict(n=len(rows), active=len({r["entry"] for r in rows}),
                wins=sum(r["y"]["win"] for r in rows), net=compound(weekly),
                stress=compound(stress), dd=float(max(1-equity/np.maximum.accumulate(equity)))), returns


def concentration(matrix, names, axis):
    # Contributions in units of initial capital, including compounding.
    start = np.r_[1., np.cumprod(1+matrix.sum(1))[:-1]]
    values = (matrix*start[:, None]).sum(axis)
    top = [i for i in np.argsort(-values) if values[i] > 0][:3]
    total = values[values > 0].sum()
    def omit(indices):
        kept = np.delete(matrix, indices, axis=1-axis)
        return compound(kept.sum(1))
    return dict(names=[names[i] for i in top],
                share=float(values[top].sum()/total) if top else None,
                withoutOne=omit(top[:1]), withoutThree=omit(top))


def panel(key, rows, expected):
    assets, start, end = WINDOWS[key]
    times = schedule(start, end)
    base, matrix = metrics(rows, times, assets)
    if any(not np.isclose(base[k], expected[k], rtol=0, atol=1e-10) for k in base):
        raise ValueError("Phase 57 baseline mismatch")
    filters = dict(original=base)
    for name, keep in (("pause", lambda x: not x["falling"]),
                       ("bounce", lambda x: x["location"] > .5)):
        filters[name], _ = metrics([r for r in rows if keep(r["x"])], times, assets)
    profiles = {}
    for label in (0, 1):
        group = [r["x"] for r in rows if r["y"]["win"] == label]
        profiles[str(label)] = {f: float(np.mean([x[f] for x in group])) if group else None
                                for f in FEATURES}
    dates = [datetime.fromtimestamp(int(t)/1000, timezone.utc).date().isoformat() for t in times]
    return dict(filters=filters, profiles=profiles, coins=concentration(matrix, assets, 0),
                weeks=concentration(matrix, dates, 1))


def report():
    data = json.loads(FILE.read_text(encoding="utf8"))
    if data["id"] != ID or (ROOT/"protocol.json").read_text(encoding="utf8") != RAW:
        raise ValueError("Protocol mismatch")
    if data["digest"] != hashlib.sha256(DATA.read_bytes()).hexdigest():
        raise ValueError("Dataset mismatch")
    return data


def run():
    register()
    with execution_lock(ROOT/"study"):
        if not FILE.exists():
            prior = prior_report()["panels"]
            groups = {key: samples(key) for key in WINDOWS}
            panels = {k: panel(k, rows, prior[k]["rows"]["any"]["scores"]["revert"])
                      for k, rows in groups.items()}
            atomic(DATA, dataset(groups))
            atomic(FILE, dict(id=ID, digest=hashlib.sha256(DATA.read_bytes()).hexdigest(), panels=panels))
        return report()


if __name__ == "__main__":
    for key, p in run()["panels"].items():
        print(key, p)
