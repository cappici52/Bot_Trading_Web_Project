from pathlib import Path
import hashlib
from .history29 import ROOT,PRIOR,history,schedule,read,atomic,now_ms
from .replay29 import evaluate,CANDIDATES
from .runtime import execution_lock

PANELS = ("early","dev","transfer","future")
CHECKS = {"net","stress","beat","dd","interval","shock"}


def fingerprint():
    h = hashlib.sha256()
    for name in ("history29","exposure29","replay29","study29","cost27","study27"):
        h.update(Path(__file__).with_name(name+".py").read_bytes().replace(b"\r\n",b"\n"))
    return h.hexdigest()


def qualified(panels):
    def passes(panel,k):
        checks = panel.get("rows",{}).get(k,{}).get("checks",{})
        return set(checks)==CHECKS and all(v is True for v in checks.values())
    return [k for k in CANDIDATES if all(passes(panels.get(p,{}),k) for p in PANELS)]


def compare(panel,key):
    old = read(PRIOR/"comparison.json")
    if key not in ("dev","early") or not old:
        return
    for rule in ("hold","trend","cash"):
        for metric in ("total","dd","stress"):
            if abs(old[key]["BTCUSDT"]["rows"][rule][metric]-panel["rows"][rule][metric])>1e-10:
                raise ValueError("Phase 28 reconciliation failed")


def run():
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"research"):
        at = now_ms()
        path = ROOT/"protocol.json"
        plan = read(path)
        code = fingerprint()
        if not plan:
            plan = dict(**schedule(at),sha=code)
            atomic(path,plan)
        if plan["sha"]!=code:
            raise ValueError("Protocol changed")
        panels = {}
        for key in PANELS:
            if key=="future" and at<plan["release"]:
                continue
            dest = ROOT/(key+"-study.json")
            saved = read(dest)
            if not saved:
                result = evaluate(*history(key,plan,at))
                compare(result,key)
                atomic(dest,dict(sha=code,panel=result))
            else:
                if saved["sha"]!=code:
                    raise ValueError("Study version mismatch")
                result = saved["panel"]
            panels[key] = result
        old = read(ROOT.parent/"phase23"/"study.json")
        ref = None
        if old:
            row = old["rows"]["adaptive"]
            ref = dict(start=old["start"],end=old["end"],total=row["net"],dd=row["dd"])
        return dict(plan=plan,panels=panels,prior=ref,passed=qualified(panels))


if __name__=="__main__":
    d = run()
    print(d["plan"],d["passed"])
    for name,p in d["panels"].items():
        print(name)
        for k,r in p["rows"].items():
            print(k,*(round(100*r[m],2) for m in ("total","dd","lower")),r["whips"])
