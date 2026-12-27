"""Historical test once after training and threshold selection. No trading endpoint."""
import json
import numpy as np

from .archive59 import ROOT, ID, RAW, HELD, atomic, register, execution_lock
from .learning59 import calendar, examples, fit, FEATURES, describe
from .learning55 import reliability
from .phase56 import blocks, score

FILE = ROOT/"results.json"


def evaluate(test, coverage, models, prior):
    times = calendar("test")
    idx = blocks(len(times))
    pos = (np.searchsorted(times, test.entry), [HELD.index(s) for s in test.symbol])
    def matrix(values, dtype=float):
        a = np.zeros((len(times), len(HELD)), dtype=dtype)
        a[pos] = values
        return a
    normal, stress = matrix(test.net), matrix(test.stress)
    base, costly = normal.mean(1), stress.mean(1)
    y = test.win.to_numpy()
    results = {}
    for key in ("all", *models):
        if key == "all":
            threshold = None
            p = np.full(len(y), prior, dtype=float)
            mask = np.ones(len(y), bool)
        else:
            model, threshold = models[key]
            p = model.predict_proba(test[list(FEATURES)])[:, 1]
            mask = p >= threshold if threshold is not None else np.zeros(len(y), bool)
        take = matrix(mask, bool)
        r = score(take, normal, stress, base, costly, idx, coverage, tail=.05/4)
        if key == "all":
            r["failed"] = []
        r.update(threshold=threshold, active=int(take.any(1).sum()),
                 brier=reliability(y,p)["brier"])
        results[key] = r
    return results


def report():
    data = json.loads(FILE.read_text(encoding="utf8"))
    if data["id"] != ID or (ROOT/"protocol.json").read_text(encoding="utf8") != RAW:
        raise ValueError("Invalid protocol")
    return data


def run():
    register()
    with execution_lock(ROOT/"study"):
        if not FILE.exists():
            train, a = examples("train")
            valid, b = examples("validation")
            models = fit(train, valid)
            test, c = examples("test")
            sets = dict(train=describe(train,a), validation=describe(valid,b), test=describe(test,c))
            results = evaluate(test, c, models, float(train.win.mean()))
            atomic(FILE, dict(id=ID, assets=HELD, sets=sets, results=results))
        return report()


if __name__ == "__main__":
    print(run())
