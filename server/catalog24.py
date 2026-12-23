"""Unauthenticated market data only."""
import time
import re
import math
import httpx
from .market_data.binance import REST, WS, retry_delay
from .meta_history import atomic
from .confirm19 import read
from .horizons import ROOT as ARENA, DAY

ROOT = ARENA.parent / "phase24"
EXCLUDE = set("USDC USDP TUSD BUSD DAI FDUSD USDE USD1 U USDS USDD USDG PYUSD XUSD BFUSD EUR EURC TRY BRL GBP AUD PLN RUB JPY ZAR UAH MXN IDR PAXG XAUT WBETH BETH WBTC".split())


def get(client, route, **params):
    if route not in ("exchangeInfo", "ticker/24hr", "klines", "time"):
        raise ValueError(route)
    path = ROOT / "pause.json"
    if (read(path) or {}).get("until", 0) > time.time():
        raise RuntimeError("Provider cooldown")
    time.sleep(.45)
    r = client.get(REST + "/" + route, params=params)
    if r.status_code in (401,403,418,429,451):
        atomic(path, dict(until=time.time()+max(3600, retry_delay(r.headers.get("Retry-After","")))))
    if route == "klines" and r.status_code == 400 and r.json().get("code") == -1121:
        return []
    r.raise_for_status()
    return r.json()


def select(info, ticks, now):
    spot = {x["symbol"]: x for x in info["symbols"] if x["isSpotTradingAllowed"]}
    pool = {}
    for x in ticks:
        s = x["symbol"]
        m = spot.get(s)
        if not m or m["status"] != "TRADING" or m["quoteAsset"] != "USDT":
            continue
        base = m["baseAsset"]
        if base in EXCLUDE or not re.fullmatch("[A-Z0-9]{1,20}", base) or s != base+"USDT":
            continue
        if base.endswith(("UP","DOWN","BULL","BEAR","USD")) or base in {
            "SOXLB","NVDAB","SNDKB","ANTB","MSTRB","SOXSB","TSLAB","AAPLB","SPYB","QQQB"}:
            continue
        b,a,v = map(float,(x["bidPrice"],x["askPrice"],x["quoteVolume"]))
        if (0 < b < a <= b*1.002 and 5e6 <= v < math.inf
                and 0 <= now-x["closeTime"] <= 60000):
            pool[s] = v
    return dict(spot=len(spot), eligible=len(pool), at=now,
                symbols=sorted(pool,key=lambda s:(-pool[s],s))[:30])


def discover():
    with httpx.Client(timeout=25) as c:
        info = get(c,"exchangeInfo")
        ticks = get(c,"ticker/24hr")
        return select(info,ticks,get(c,"time")["serverTime"])
