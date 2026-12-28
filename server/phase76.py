"""One locked macro-filter replication. No trading or live state."""
import json

import pandas as pd

from . import archive76
from .archive76 import PLAN, ROOT, MONTHS
from .panel26 import daily
from .phase75 import DAY, panel, atomic, execution_lock

FILE = ROOT/"report.json"


def study():
    start, end = (int(pd.Timestamp(PLAN[k],tz="UTC").timestamp()*1000) for k in ("start","end"))
    frames = {s:archive76.load(s) for s in PLAN["assets"]}
    # Phase 75 uses Phase 24 daily candles for these dates. December is warm-up only.
    first = int(MONTHS[1].timestamp()*1000)
    warm = frames["BTCUSDT"].close.loc[:first-1]
    groups = warm.groupby(warm.index//DAY*DAY)
    closes = pd.concat([groups.last().where(groups.count()==1440),
                        daily("BTCUSDT").close.loc[first:end-1]],verify_integrity=True)
    result = panel(frames,closes,start,end,macro_only=True)
    return dict(plan=PLAN,panels={"repeat":result},passed=not result["failed"])


def run():
    archive76.register()
    with execution_lock(ROOT/"study"):
        if not FILE.exists():
            atomic(FILE,study())
        data = json.loads(FILE.read_text(encoding="utf8"))
        p = data["panels"]["repeat"]
        if (data["plan"]!=PLAN or data["passed"]!=(not p["failed"]) or
                set(p["scores"])!={"original","macro"}):
            raise ValueError("Invalid replication report")
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study76.json",data)
        return p


if __name__=="__main__":
    result = run()
    for key,row in result["scores"].items():
        print(key,{k:v for k,v in row.items() if k!="curve"})
    print({k:result[k] for k in ("failed","coverage","edge","cash","breakdown")})
