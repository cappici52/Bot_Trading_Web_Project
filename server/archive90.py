"""Local research only. Never read a running trading database."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import archive88, phase89
from .archive61 import SYMBOLS, verify_cutoff
from .meta_history import atomic, execution_lock

ROOT = phase89.ROOT.parent/"phase90"
FOLDS = ["2024","extra","2025"]
FIELDS = ["btc","eth","up","volatility","rising1h","rising4h","rising1d",
          "stronger","active","near","room","rr","position"]
PLAN = dict(version=1,prior=phase89.PLAN,fields=FIELDS,folds=FOLDS,
            fit="Initial Oct23-Mar24, expanding before each evaluation. "
                "Purge full potential holding duration after entry. Training-only scaling. "
                "Logistic C=.1 and depth-1 gradient boosting 40 trees, learning rate .05. "
                "Predict net>0 and stop exit separately. Conditional mean net wins and losses "
                "per risk unit from training data. Positive EV only.",
            gates="Diagnostic on previously studied windows. Require >=100 total kept and >=20 "
                  "each, positive net and stressed per window, better pooled Brier for both "
                  "targets than training rates, ECE <=.05 both. Positive paired stressed bounds "
                  "vs cash, all, no BTC and Phase89, 30-day blocks 20000 draws .05/8. No promotion.")


def prepare():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"prepare"):
        path = ROOT/"protocol.json"
        if not path.exists():
            atomic(path,PLAN)
        if json.loads(path.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Phase 90 protocol changed")
        target = ROOT/"initial.json"
        if not target.exists():
            with ProcessPoolExecutor(max_workers=3) as pool:
                panels = dict(zip(SYMBOLS,pool.map(phase89.replicate,SYMBOLS),strict=True))
            atomic(target,dict(plan=PLAN,panels=panels))
        data = json.loads(target.read_text(encoding="utf8"))
        if data["plan"]!=PLAN or set(data["panels"])!=set(SYMBOLS):
            raise ValueError("Invalid initial archive")
        return data["panels"]


if __name__=="__main__":
    prepare()
