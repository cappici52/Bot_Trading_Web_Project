"""Freeze annual Phase 111 fits from development coins only."""
import hashlib
import json
from pathlib import Path

from .archive108 import FINAL
from .meta_history import execution_lock
from .phase108 import HOLD, jan
from .phase109 import DEV, ROOT, FIRST, END, inputs, select
from .phase111 import FIELDS, prepare, fit_screen

FOLDER = ROOT.parent / "phase112"
SCALES = [1, 1.5, 2, 3]
RULES = dict(minTrades=50, maxShare=.5, positiveDouble=True, positivePairedLower=True)


def protocol():
    files = ("freeze112", "inputs111", "phase111", "phase110", "phase109", "phase108", "phase107")
    return dict(version=1, fields=list(FIELDS), train=list(DEV), test=list(FINAL),
                begin=HOLD, end=END, scales=SCALES, rules=RULES,
                source={f: hashlib.sha256(Path(__file__).with_name(f+".py").read_text(
                    encoding="utf-8").encode()).hexdigest() for f in files})


def fit(rows, year):
    train = select(rows, 0, FIRST, jan(year))
    if any(r["symbol"] not in DEV for r in train):
        raise ValueError("Training assets must be development coins")
    model, cutoff = fit_screen(train)
    scale, logistic = model.steps[0][1], model.steps[1][1]
    return dict(n=len(train), cutoff=cutoff, mean=scale.mean_.tolist(), sd=scale.scale_.tolist(),
                coef=logistic.coef_[0].tolist(), intercept=float(logistic.intercept_[0]))


def run():
    if set(DEV) & set(FINAL):
        raise ValueError("Overlapping cohorts")
    FOLDER.mkdir(parents=True, exist_ok=True)
    with execution_lock(FOLDER/"research"):
        _, rows, _ = inputs(DEV)
        complete = prepare(select(rows, 0, FIRST, END))
        lock = dict(plan=protocol(), models={str(y): fit(complete, y) for y in (2023, 2024, 2025)})
        path = FOLDER/"frozen.json"
        if not path.exists():
            with path.open("x") as f:
                json.dump(lock, f, allow_nan=False)
        if json.loads(path.read_text()) != lock:
            raise ValueError("Frozen Phase 112 model mismatch")
        print("Frozen", [v["n"] for v in lock["models"].values()])


if __name__ == "__main__":
    run()
