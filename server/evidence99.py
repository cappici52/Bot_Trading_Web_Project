"""Read-only research context. No write access to any study or order path."""
import asyncio
import json
import math
from pathlib import Path

import httpx

from .phase96 import ROUTES
from .signals98 import BTC, HOUR, MINUTE, bars, state

ROOT = Path(__file__).resolve().parents[1] / "data"


def finite(x):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError("Missing result")
    return x


def archive(data, rule):
    phase, name = rule.split("-")
    study = next(x for x in data["studies"] if x["phase"] == int(phase))
    table = next(t for t in study["tables"] if t["group"] == "all")
    name = "relative/stronger" if name == "stronger" else name
    row = next(r for r in table["rows"] if r["name"] == name)
    nets = [finite(row["values"][k]["net"]) for k in table["evaluated"]]
    return dict(positive=sum(v > 0 for v in nets), windows=len(nets), failed=study["failed"])


def replay(data, symbol):
    # Phase 93 provides marginal symbol cuts, not joint symbol / regime / strategy results.
    out = {}
    for action, group in data["groups"].items():
        rows = []
        for method in group["methods"]:
            result = method["cuts"]["symbol"].get(symbol)
            if result and result["closed"]:
                rows.append(dict(mode=method["mode"], target=method["target"],
                                 closed=finite(result["closed"]), net=finite(result["net"]),
                                 stress=finite(result["stress"])))
        out[action] = rows
    return out


def history(symbol, market):
    rule = ROUTES.get(market)
    out = {}
    for phase in range(93, 98):
        try:
            data = json.loads((ROOT / f"phase{phase}" / "report.json").read_text(encoding="utf8"))
            if phase == 93:
                result = replay(data, symbol)
            elif phase == 94:
                if not rule:
                    continue
                result = archive(data, rule)
            elif phase == 95:
                r = next(r for r in data["ranking"] if r["name"] == rule and r["complete"])
                result = {k: finite(r[k]) for k in ("worst", "stress", "dd", "buys")}
            elif phase == 96:
                if not market or data["plan"]["routes"] != ROUTES:
                    continue
                rows = [p["scores"]["router"]["states"][market] for p in data["panels"].values()]
                result = {k: sum(finite(r[k]) for r in rows) for k in ("count", "wins", "pnl")}
            else:
                rows = list(data["panels"].values())
                result = dict(windows=len(rows), **{
                    mode: min(finite(p[mode]["scores"]["router"]["net"]) for p in rows)
                    for mode in ("normal", "stress")})
            out[str(phase)] = dict(at=finite(data["at"]), **result)
        except (OSError, KeyError, StopIteration, ValueError, TypeError, AttributeError):
            continue
    return out


def forward(data, symbol, now):
    if (data["paused"] or data["error"] or not data["start"] or
            not 0 <= now - data["last"] <= 5000 or symbol not in data["quotes"] or
            data["quotes"][symbol]["valid"] <= now):
        return None
    b = data["books"]["B"]
    return dict(at=data["last"], valid=min(data["last"]+5000, data["quotes"][symbol]["valid"]),
                closed=finite(b["sells"]), realized=finite(b["realized"]),
                holding=symbol in b["positions"], pending="B"+symbol in data["pending"],
                gaps=finite(data["gaps"]))


async def snapshot(book, symbol, clock):
    now = clock()
    cut = (now-MINUTE)//HOUR*HOUR
    market = None
    relative = None
    try:
        btc = bars(book, BTC, "1h", cut, 25)
        market = state(btc)
        if symbol != BTC:
            coin = bars(book, symbol, "1h", cut, 25)
            relative = coin[-1].close/coin[0].close > btc[-1].close/btc[0].close
    except (ValueError, ZeroDivisionError):
        pass
    reports = await asyncio.to_thread(history, symbol, market)
    try:
        async with httpx.AsyncClient(timeout=1.5, trust_env=False) as client:
            r = await client.get("http://127.0.0.1:8799/api/race98")
            r.raise_for_status()
            reports["98"] = forward(r.json(), symbol, clock())
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        pass
    return dict(symbol=symbol, market=market, relative=relative, rule=ROUTES.get(market),
                valid=cut+HOUR+MINUTE, reports=reports)
