from .catalog24 import ROOT, read


def diagnose():
    report = read(ROOT/"study.json")
    if not report:
        return None
    rows = [r for r in report["rows"] if r["method"]=="model" and r["n"]]
    return summarize(rows)


def summarize(rows):
    n = sum(r["n"] for r in rows)
    if not n:
        return None
    net = sum(r["net"]*r["n"] for r in rows)/n
    cost = sum((r["net"]-r["stress"])*r["n"] for r in rows)/n
    return dict(n=n,gross=net+cost,cost=cost,net=net,periods=rows)
