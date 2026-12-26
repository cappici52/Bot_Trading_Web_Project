"""One-shot research. Only qualifying IDs may get a separate, stopped paper ledger."""
import time
from .protocol42 import ROOT, REPORT, RULES, WINDOWS, DESIGN, FINGERPRINT, register, calendar
from .transfer42 import evaluate, assess
from .edge_history import verify_cutoff
from .runtime import execution_lock
from .meta_history import atomic
from .confirm19 import read
from .strategy_forward import open_book
from .engine import Engine
from .models import Settings


def qualified(panels):
    if [p["key"] for p in panels]!=list(WINDOWS):
        raise ValueError("Incomplete validation")
    expected = [(key,s) for key in RULES for s in (1.,.5)]
    winners = set(expected)
    for p in panels:
        dates,names = calendar(p["key"])
        if (p["start"]!=dates[0] or p["end"]!=dates[-1] or tuple(p["names"])!=names
                or [r["key"] for r in p["refs"]]!=["btc","basket"]
                or [(r["key"],r["size"]) for r in p["rows"]]!=expected):
            raise ValueError("Mismatched cohort")
        for row in p["rows"]:
            failures = assess(row,p["refs"])
            if len(row["bounds"])!=2 or failures!=row["failures"]:
                raise ValueError("Mismatched decision")
            if failures:
                winners.discard((row["key"],row["size"]))
    return [f"{k}-{int(s*100)}" for k,s in sorted(winners)]


def prepare_paper(panels,root):
    # No exchange, quote ingestion, order submission or automatic start.
    eligible = qualified(panels)
    for name in eligible:
        root.mkdir(parents=True,exist_ok=True)
        with open_book(root/(name+".sqlite3")) as book:
            engine = Engine(book,production=True)
            if not book.existed:
                engine.configure(Settings(usdt_capital=DESIGN["initial"]))
                engine.halt(True)
            if not engine.halted:
                raise RuntimeError("Unexpected active account")
    return eligible


def report():
    data = read(REPORT)
    if (not data or data["protocol"]!=FINGERPRINT
            or data["eligible"]!=qualified(data["panels"])):
        raise ValueError("Incomplete validation")
    # Never present an untraded zero-contribution asset as a profitable leader.
    for panel in data["panels"]:
        for row in panel["rows"]:
            if row["contribution"]<=0:
                row["best"] = row["without"] = None
    return data


def build():
    with execution_lock(ROOT/"study"):
        verify_cutoff()
        register()
        if REPORT.exists():
            return report()
        panels = [evaluate(k) for k in WINDOWS]
        eligible = prepare_paper(panels,ROOT/"paper")
        data = dict(protocol=FINGERPRINT,panels=panels,eligible=eligible,at=time.time_ns()//1000000)
        atomic(REPORT,data)
        return report()


if __name__=="__main__":
    data = build()
    print("Eligible",data["eligible"])
    for p in data["panels"]:
        print(p["key"],"BTC/basket",*[round(r["net"]*100,2) for r in p["refs"]])
        for r in p["rows"]:
            print(r["key"],r["size"],*[round(r[k]*100,2) if r[k] is not None else None for k in ("net","dd","stress","without")],
                  r["best"],r["failures"])
