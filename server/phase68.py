"""Matched 25% BTC/ETH sleeve with inverse volatility and the Phase 67 cash gate."""
import json
import math

from . import phase67 as prior
from .phase67 import PAIR, BTC, ETH, base, atomic, execution_lock

ROOT = prior.ROOT.parent / "phase68"
CONTROLS = ("rotation", "matched", "constant", "cash")
PLAN = dict(version=1, prior=prior.PLAN, controls=list(CONTROLS), window=30,
            rule="inverse daily return volatility, BTC share clamped to 25-75%, same active dates")


def allocations(close, dates):
    plans = prior.allocations(close, dates)
    sigma = close.pct_change(fill_method=None).rolling(PLAN["window"]).std().shift(prior.PLAN["delay"])
    adaptive = {}
    for t, weights in plans["matched"].items():
        adaptive[t] = {}
        if not weights:
            continue
        b, e = (sigma.at[t, s] for s in PAIR)
        if not all(math.isfinite(v) and v >= 0 for v in (b, e)):
            raise ValueError("Volatility unavailable")
        share = min(.75, max(.25, e/(b+e))) if b+e else .5
        total = sum(weights.values())
        adaptive[t] = {BTC: float(total*share), ETH: float(total*(1-share))}
    return {"adaptive": adaptive, **plans}


def run():
    base.verify_cutoff()
    ROOT.mkdir(exist_ok=True, parents=True)
    with execution_lock(ROOT/"study"):
        path = ROOT/"protocol.json"
        if not path.exists():
            atomic(path, PLAN)
        if json.loads(path.read_text(encoding="utf8")) != PLAN:
            raise ValueError("Protocol mismatch")
        frames = {s: prior.history(s) for s in PAIR}
        result = {key: prior.panel(frames, key, strategy="adaptive",
                                   allocate=allocations, controls=CONTROLS)
                  for key in ("dev", "test")}
        result["passed"] = all(not x["failed"] for x in result.values())
        result["plan"] = PLAN
        atomic(ROOT/"results.json", result)
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True, parents=True)
        atomic(public/"rotation68.json", result)
        return result


if __name__ == "__main__":
    result = run()
    for key in ("dev", "test"):
        p = result[key]
        print(key, p["failed"], p["edges"])
        for k, row in p["rows"].items():
            print(k, *(round(row[m]*100, 2) for m in ("net", "stress", "drawdown")))
