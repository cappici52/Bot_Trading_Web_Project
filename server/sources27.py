"""Public research data. Never supply execution quotes."""
import hashlib
import io
import zipfile
import httpx
import numpy as np
import pandas as pd
from .panel26 import ROOT as PRIOR, DEV, NEW, DAY, daily, parse, verify_cutoff, DB
from .catalog24 import get
from .meta_history import atomic, now_ms, get as archive
from .confirm19 import read
from .runtime import execution_lock

ROOT = PRIOR.parent/"phase27"
BASE = "https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/"
EXPLORE = DEV+NEW
BLIND = tuple(s+"USDT" for s in "CHZ COTI DENT HOT IOST IOTX LRC MANA STORJ ZEN".split())
START, FIRST, END = (int(pd.Timestamp(d,tz="UTC").timestamp()*1000)
                     for d in ("2021-11-01","2022-01-03","2024-06-10"))


def funding_file(raw,digest,month):
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError("Archive checksum")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if len(z.infolist())!=1 or z.infolist()[0].file_size>200000:
            raise ValueError("Archive size")
        x = pd.read_csv(z.open(z.infolist()[0]))
    t = x.calc_time
    if (x.empty or not t.is_unique or not t.is_monotonic_increasing
            or not (x.funding_interval_hours==8).all() or not np.isfinite(x.last_funding_rate).all()
            or not (pd.to_datetime(t,unit="ms",utc=True).dt.strftime("%Y-%m")==month).all()):
        raise ValueError("Funding data")
    return [[int(a),float(b)] for a,b in zip(t,x.last_funding_rate)]


def download():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"download"), httpx.Client(timeout=25) as c:
        if (read(ROOT/"cooldown.json") or 0)>now_ms():
            raise RuntimeError("Provider cooldown")
        for s in BLIND+EXPLORE:
            path = ROOT/(s+".json")
            if path.exists():
                continue
            if (s in DEV and DB.exists()) or (s in NEW and (PRIOR/(s+".json")).exists()):
                continue
            raw = get(c,"klines",symbol=s,interval="1d",startTime=START,endTime=END+DAY-1,limit=1000)
            data = [parse(r,START,END+DAY) for r in raw]
            if not data:
                raise ValueError("Missing "+s)
            atomic(path,data)
        for m in pd.date_range("2021-12-01","2024-06-01",freq="MS").strftime("%Y-%m"):
            path = ROOT/(m+".json")
            if path.exists():
                continue
            url = BASE+"BTCUSDT-fundingRate-"+m+".zip"
            try:
                sha = archive(c,url+".CHECKSUM",ROOT).decode().split()[0]
                rows = funding_file(archive(c,url,ROOT),sha,m)
                atomic(path,rows)
            except (httpx.HTTPError,ValueError,zipfile.BadZipFile,KeyError) as e:
                print("Funding unavailable",m,str(e)[:180])
                break


def rates():
    rows = [row for p in sorted(ROOT.glob("20??-??.json")) for row in read(p)]
    return pd.Series({t:v for t,v in rows},dtype=float).sort_index()


def bars(s):
    if s in BLIND+EXPLORE and (ROOT/(s+".json")).exists():
        x = pd.DataFrame(read(ROOT/(s+".json")),columns="t open high low close volume buy".split()).set_index("t")
    elif s in EXPLORE:
        x = daily(s).loc[START:END]
    else:
        raise ValueError("Outside study")
    if not x.index.equals(pd.RangeIndex(START,END+DAY,DAY)):
        raise ValueError("Incomplete history "+s)
    return x


if __name__=="__main__":
    download()
    print("Funding observations",len(rates()))
    for symbol in EXPLORE+BLIND:
        bars(symbol)
    print("Verified",len(EXPLORE+BLIND),"spot histories")
