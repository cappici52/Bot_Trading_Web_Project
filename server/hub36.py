"""Read-only summaries from fixed Paper Desk loopback services."""
import asyncio
import math
import httpx
from .engine import now_ms
from .strategy_forward import NORMAL

SOURCES = {"desk":(8778,"state"),"shadow":(8778,"strategy-forward"),
           "league":(8778,"league"),"study":(8778,"allocation-forward"),
           "styles":(8779,"horizons"),"lab":(8793,"lab"),"plans":(8798,"planner")}


def amount(value):
    if value is None:
        return None
    if isinstance(value,bool) or not math.isfinite(value):
        raise ValueError("Invalid amount")
    return value


def portfolios(name,d,at):
    rows = []
    def add(role,equity,capital,fee=None,currency="USDT",enabled=True,friction=None):
        equity = amount(equity) if enabled else None
        profit = equity-capital if equity is not None and capital else None
        rows.append(dict(role=role,currency=currency,equity=equity,profit=profit,
                         percent=100*profit/capital if profit is not None else None,
                         fee=amount(fee),friction=amount(friction)))
    if name=="desk":
        for r in d["accounts"]:
            unit = r["currency"]
            add(unit,r["equity"],d["settings"][unit.lower()+"_capital"],currency=unit)
    elif name=="shadow":
        for role,r in d["arms"].items():
            capital = NORMAL.usdt_capital
            ret = r["net_return_pct"]
            cost = r["costs"]
            add(role,None if ret is None else capital*(1+ret/100),capital,cost["fees"],
                enabled=d["alive"] and d["fresh_quotes"],friction=cost["slippage"]+cost["spread"])
    elif name=="study":
        for role,r in d["rows"].items():
            add(role,r["equity"],d["capital"],r["fees"],enabled=d["state"] in ("running","complete"))
    elif name in ("league","styles"):
        fresh = d["fresh"] and 0<=at-d["updated" if name=="league" else "at"]<=5000
        for r in d["rows"]:
            costs = r if name=="league" else r.get("stats") or {}
            add(r["role"],r["equity"],d["capital"] if name=="league" else 10000,costs.get("fees"),
                enabled=fresh and r.get("enabled",True),friction=costs.get("slippage"))
    elif name=="lab":
        q = d["quote"]
        fresh = q and 0<=at-q["event"]<=5000 and not d["failed"]
        for role,r in d["book"].items():
            equity = r["cash"]+r["units"]*q["bid"] if fresh else None
            add(role,equity,10000,r["fees"],friction=r["cost"]-r["fees"])
    rows.sort(key=lambda r:(r["percent"] is None,-(r["percent"] or 0),r["role"]))
    if name!="desk":
        for r in rows:
            if r["percent"] is not None:
                r["rank"] = 1+sum(x["percent"] is not None and x["percent"]>r["percent"] for x in rows)
    return rows


def summarize(name,d,at):
    if name=="plans":
        scans = {s:dict(score=r["plan"]["score"],style=r["plan"]["style"],action=r["plan"]["action"])
                 for s,r in d["scans"].items() if r["at"]<=at<=r["valid"]}
        return dict(scans=scans,queue=len(d["queue"]),news=d["news"],paused=d["paused"])
    status = d.get("state") if name=="study" else d.get("bot_mode")
    if d.get("paused") or d.get("halted"):
        status = "paused"
    if d.get("failed"):
        status = "failed"
    return dict(rows=portfolios(name,d,at),status=status,started=d.get("started") or d.get("started_at"),
                nextSlot=d.get("slot"),observed=d.get("observed"),end=d.get("earliest_end"))


async def overview():
    async def fetch(client,name):
        port,route = SOURCES[name]
        try:
            response = await client.get(f"http://127.0.0.1:{port}/api/{route}")
            response.raise_for_status()
            return summarize(name,response.json(),now_ms())
        except (httpx.HTTPError,ValueError,KeyError,TypeError,AttributeError,OverflowError):
            return None
    async with httpx.AsyncClient(timeout=3,trust_env=False,follow_redirects=False) as client:
        parts = await asyncio.gather(*(fetch(client,name) for name in SOURCES))
    return dict(at=now_ms(),groups=dict(zip(SOURCES,parts)))
