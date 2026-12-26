"""Build one local report. No historical data passes into a live service."""
import json
import os
import subprocess
import time

from .allocation39 import ROOT, PRIOR, evaluate
from .edge_history import verify_cutoff
from .meta_history import atomic
from .runtime import execution_lock

REPORT = ROOT/"comparison.json"


def build():
    ROOT.mkdir(exist_ok=True, parents=True)
    with execution_lock(ROOT/"comparison"):
        if REPORT.exists():
            return json.loads(REPORT.read_text(encoding="utf8"))
        verify_cutoff()
        daily = evaluate()
        interpreter = PRIOR/"env"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        raw = subprocess.check_output([str(interpreter),"-m","server.five39"],
                                      cwd=ROOT.parents[1], timeout=600, text=True)
        five = json.loads(raw)
        data = dict(version=1,at=time.time_ns()//1000000,daily=daily,five=five)
        atomic(REPORT,data)
        return data


if __name__=="__main__":
    data = build()
    for group in ("daily","five"):
        for r in data[group]["rows"]:
            print(group,r["key"],{k:round(r[k],5) for k in
                  ("net","dd","stress","sharpe","costs","early","late","exposure","count","wins")
                  if k in r},r.get("verdict"))
