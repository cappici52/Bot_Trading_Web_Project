"""Read existing summary reports only. Never fit, unseal, or change a trading rule."""
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from time import time

from .meta_history import atomic

BASE = Path(__file__).resolve().parents[1]
FILES = {18:"results",19:"research",21:"study",22:"report",23:"study",24:"study",
         25:"results",26:"results",27:"study",28:"comparison",31:"study",32:"study",
         35:"technical",38:"arena",39:"comparison",40:"exits",41:"rotation",42:"validation",
         43:"regimes",46:"replay",47:"holding",48:"exits",49:"allocation",50:"dynamic",
         51:"transfer",52:"stability",53:"reentry",54:"screen",55:"pooled",56:"results",
         57:"results",58:"results",59:"results"}
PUBLIC = {61:"scanner",63:"exits",64:"filters",**dict.fromkeys(range(65,69),"rotation"),
          **dict.fromkeys([*range(70,77),*range(78,91),93],"study")}


def number(v):
    return v if type(v) in (int,float) and math.isfinite(v) else None


def date(ms):
    return datetime.fromtimestamp(ms/1000,timezone.utc).date().isoformat()


def indexed(rows,*fields):
    out = {}
    for row in rows:
        key = " / ".join(str(row[k]) for k in fields)
        if key in out:
            raise ValueError("Duplicate method "+key)
        out[key] = row
    return out


def rank(phase,group,windows,unit="%",field="net",dates=None):
    """Compare the same windows only. Extra development columns are descriptive."""
    if not windows or not all(isinstance(v,dict) for v in windows.values()):
        raise ValueError("Missing windows")
    keys = [k for k in windows if k not in ("train","dev")] or list(windows)
    rows = []
    for name in sorted(set().union(*windows.values())):
        values = {}
        for w,scores in windows.items():
            x = scores.get(name)
            if not x:
                continue
            n = number(x.get("n",x.get("count",x.get("closed"))))
            v = number(x.get(field))
            if v is None or n==0 and name!="cash":
                continue
            stress = number(x.get("stress")) if phase not in (17,46,61) else None
            dd = number(x.get("dd")) if phase not in (17,38,40) else None
            values[w] = dict(net=v,stress=stress,cost=number(x.get("cost")) if phase==93 else None,
                             gross=number(x.get("gross")) if phase in (86,87,88,89,90,93) else None,dd=abs(dd) if dd is not None else None,n=n)
        sample = [values[k] for k in keys if k in values]
        complete = len(sample)==len(keys)
        stressed = [s["stress"] for s in sample if s["stress"] is not None]
        rows.append(dict(name=name,values=values,positive=sum(s["net"]>0 for s in sample),
                         worst=min(s["net"] for s in sample) if complete else None,
                         stress=min(stressed) if len(stressed)==len(keys) else None))
    if not rows:
        raise ValueError("No observations")
    rows.sort(key=lambda r:(r["worst"] is None,-(r["worst"] or 0),r["name"]))
    return dict(group=group,unit=unit,windows=list(windows),evaluated=keys,dates=dates or {},rows=rows)


def tables(i,a):
    out = []

    def add(windows,group="all",unit="%",field="net",source=None):
        dates = {k:[date(x["start"]),date(x["end"])] for k,x in (source or {}).items()
                 if k in windows and number(x.get("start")) and number(x.get("end"))}
        out.append(rank(i,group,windows,unit,field,dates))

    def single(rows,group="all",unit="%",field="net"):
        add({"report":rows},group,unit,field)

    if i==17:
        for k,x in a.items():
            single(x["policies"],k,"USDT")
    elif i==18:
        for role in sorted({x["role"] for x in a["rows"]}):
            add({"test":{x["rule"]:x["test"] for x in a["rows"] if x["role"]==role}},role)
    elif i==19:
        for k,x in a.items():
            single({s:x["validation"][s] for s in ("base","chosen")},k,"mean","mean")
    elif i==21:
        for k,x in a["groups"].items():
            single(indexed(x["rows"],"rule"),k)
    elif i in (22,23,32,35):
        single(a["rows"],unit="mean" if i==35 else "%",field="mean" if i==35 else "net")
    elif i==24:
        for held in (False,True):
            rows = [x for x in a["rows"] if x["held"]==held]
            add({date(t):indexed([x for x in rows if x["start"]==t],"method")
                 for t in sorted({x["start"] for x in rows})},"held" if held else "dev","mean")
    elif i==25:
        for key in sorted({x["frame"] for x in a["rows"]}):
            single(indexed([x for x in a["rows"] if x["frame"]==key],"method"),key,"mean")
    elif i==26:
        add({k:indexed(a[k],"name") for k in ("dev","held")},unit="mean")
    elif i in (27,31):
        add({k:a[k]["rows"] for k in ("dev","blind" if i==27 else "repeat")},
            field="total" if i==27 else "net")
    elif i==28:
        for coin in a["dev"]:
            add({k:a[k][coin]["rows"] for k in ("dev","early")},coin,field="total")
    elif i==29:
        add({k:p["rows"] for k,p in a.items()},field="total",source=a)
    elif i==38:
        single(indexed(a["rows"],"key"),unit="USDT")
    elif i==39:
        for k in ("daily","five"):
            single(indexed(a[k]["rows"],"key"),k)
    elif i==40:
        for p in a["groups"]:
            single(indexed(p["rows"],"key"),p["key"],"USDT")
    elif i==41:
        single({f"{x['period']}/{x['k']} {k}":v for x in a["rows"] for k,v in x["controls"].items()})
    elif i in (42,43):
        for p in a["panels"]:
            single(indexed(p["rows"],*(("key","size") if i==42 else ("key",))),p["key"])
    elif 46<=i<=50:
        add({k:a[k]["strategies" if i==46 else "stats"] for k in ("early","late")},
            field="total" if i==46 else "net")
    elif i in (51,52,53):
        for p in a["panels"]:
            scores = {k:p[k] for k in ("hold","base","scaled")} if i==52 else p["methods"]
            single(dict(scores,own=p["own"],btc=p["btc"]) if i==51 else scores,p["symbol"])
    elif i==54:
        for k,v in a["results"].items():
            single(v,k)
    elif i in (55,59):
        single(a["results"],unit="mean" if i==55 else "%")
    elif i==57:
        for key in a["panels"]["early"]["rows"]:
            add({k:p["rows"][key]["scores"] for k,p in a["panels"].items()},key)
    elif i==61:
        for side in ("BUY","SELL"):
            single({k:v[side] for k,v in a["frames"].items()},side,"mean","mean")
    elif i in (56,63,65,66,67,68,70,71,72):
        key = "all" if i==63 else "rows" if 65<=i<=68 else "scores"
        panels = {k:a[k][key] for k in ("dev","test")}
        if i==72:
            panels = {k:{f"{s} / {h}h":x for s,v in z.items() for h,x in v.items()} for k,z in panels.items()}
        add(panels,unit="mean" if i in (63,71,72) else "slot" if i==70 else "%",
            field="mean" if i==63 else "normal" if i>=70 else "net",source=a)
    elif i in (58,64,73,74,75,76,78,79,80,81,82,83,84):
        p = a["panels"]
        if i==79:
            scores = {k:{s:x[s] for s in ("original","kept")} for k,x in p.items()}
        elif i==82:
            scores = p
        else:
            key = {58:"filters",80:"portfolios"}.get(i,"scores")
            scores = {k:v[key] for k,v in p.items()}
        add(scores,unit={64:"mean",82:"USDT"}.get(i,"%"),source=p)
    elif i==85:
        for name,p in a["panels"].items():
            for rule in p["first"]["results"]:
                add({k:v["results"][rule]["scores"] for k,v in p.items()},name+" / "+rule,source=p)
    elif i==86:
        for s,p in a["panels"].items():
            add({k:v["results"] for k,v in p.items()},s,"USDT",source=p)
    elif i in (87,88,89,90):
        p = a["periods"]
        def scores(v):
            if i==87:
                return v["all"]["scores"]
            if i==88:
                return v["groups"]["all"]["scores"]
            return v["scores"]
        add({k:scores(v) for k,v in p.items()},unit="USDT",source=p)
        if i==89:
            locked = a["check"]["scores"]
            windows = {k:{s:scores(v)[s] for s in locked} for k,v in p.items()}
            add(dict(windows,check=locked),"check","USDT",source=dict(p,check=a["check"]))
    elif i==93:
        for k,g in a["groups"].items():
            if any(x["summary"]["closed"] for x in g["methods"]):
                single({x["mode"]+" / "+("TP"+str(x["target"]) if x["target"] else "trail"):x["summary"]
                        for x in g["methods"]},k,"USDT")
    if not any(r["values"] for t in out for r in t["rows"]):
        raise ValueError("No tables")
    return out


def read(base,i):
    folder = base/"data"/f"phase{i}"
    if i in PUBLIC:
        paths = {"summary":base/"web"/"public"/f"{PUBLIC[i]}{i}.json"}
    elif i==17:
        paths = {p.stem:p for p in sorted(folder.glob("report-*.json"))}
    elif i==29:
        paths = {k:folder/f"{k}-study.json" for k in ("dev","early","transfer")}
    else:
        paths = {"summary":folder/(FILES[i]+".json")}
    files = {k:json.loads(p.read_bytes()) for k,p in paths.items()}
    a = files.get("summary",files)
    if i==29:
        a = {k:v["panel"] for k,v in files.items()}
    passed = a.get("passed")
    return dict(phase=i,files=[p.relative_to(base).as_posix() for p in paths.values()],
                failed=passed is False or passed==[] or isinstance(passed,dict) and all(v is False for v in passed.values()),
                tables=tables(i,a))


def build(base=BASE):
    studies,issues = [],{}
    for i in sorted(set(FILES)|set(PUBLIC)|{17,29}):
        try:
            studies.append(read(base,i))
        except FileNotFoundError:
            issues[i] = "missing"
        except (ValueError,KeyError,TypeError,IndexError,AttributeError,OverflowError,OSError) as e:
            print(i,type(e).__name__,str(e)[:100])
            issues[i] = "invalid"
    return dict(at=int(time()*1000),studies=studies,issues=issues,
                excluded=[i for i in range(17,94) if i not in {*FILES,*PUBLIC,17,29}])


if __name__=="__main__":
    report = build()
    root = BASE/"data"/"phase94"
    root.mkdir(exist_ok=True,parents=True)
    atomic(root/"report.json",report)
    for folder in ("public","dist"):
        path = BASE/"web"/folder
        if path.is_dir():
            atomic(path/"study94.json",report)
    print(len(report["studies"]),report["issues"])
