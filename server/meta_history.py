"""Phase 17 historical research archive. Never used to obtain execution quotes."""
import hashlib
import io
import json
import time
import zipfile
from datetime import datetime, timezone

import httpx
import numpy as np
import pandas as pd

from .engine import now_ms
from .horizons import ROOT as ARENA, STYLES, SYMBOLS, MINUTE
from .market_data.binance import REST, retry_delay
from .runtime import execution_lock

ROOT = ARENA.parent/"phase17"
BASE = "https://data.binance.vision/data/spot/monthly/klines"
FIELDS = ["open","high","low","close","volume","buy"]


def atomic(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,allow_nan=False),encoding="utf8")
    tmp.replace(path)


def schedule(end):
    for i in range(60):
        start = end-pd.DateOffset(months=60-i)
        role = "D" if i<24 else "C" if i<36 else "B" if i<48 else "A"
        yield start,STYLES[role]


def parse(raw, start, step):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if len(z.infolist())!=1 or z.infolist()[0].file_size>32_000_000:
            raise ValueError("Unexpected archive contents")
        with z.open(z.infolist()[0]) as stream:
            frame = pd.read_csv(stream,header=None,usecols=[0,1,2,3,4,5,6,9])
    frame.columns = ["t",*FIELDS[:-1],"end","buy"]
    scale = 1000 if start.year>=2025 else 1
    t = frame.pop("t")
    end = frame.pop("end")
    valid = (t%(step*scale)==0)&(end==t+step*scale-1)
    frame = frame.loc[valid].copy()
    frame.index = t.loc[valid]//scale
    until = start+pd.DateOffset(months=1)
    if (frame.empty or not frame.index.is_monotonic_increasing or frame.index.has_duplicates or
            frame.index[0]<start.timestamp()*1000 or frame.index[-1]>=until.timestamp()*1000 or
            not np.isfinite(frame.to_numpy()).all() or not (
                (frame.low>0)&(frame.low<=frame.open)&(frame.low<=frame.close)&
                (frame.high>=frame.open)&(frame.high>=frame.close)&(frame.volume>=frame.buy)&(frame.buy>=0)).all()):
        raise ValueError("Invalid OHLCV or time range")
    return frame


def get(client, url, root):
    time.sleep(.20)
    response = client.get(url)
    if response.status_code in (418,429,401,403,451):
        delay = max(900,retry_delay(response.headers.get("Retry-After","")))
        if response.status_code in (401,403,451,418):
            delay = max(delay,86400)
        atomic(root/"cooldown.json",now_ms()+delay*1000)
    response.raise_for_status()
    return response.content


def download(root=ROOT):
    folder = root/"archive"
    folder.mkdir(parents=True,exist_ok=True)
    with execution_lock(root/"download"), httpx.Client(timeout=30) as client:
        limit = root/"cooldown.json"
        if limit.exists() and json.loads(limit.read_text())>now_ms():
            raise ValueError("Provider cooldown")
        at = min(now_ms(),int(json.loads(get(client,REST+"/time",root))["serverTime"]))
        end = pd.Timestamp(datetime.fromtimestamp(at/1000,timezone.utc)).normalize().replace(day=1)
        index = dict(end=str(end.date()),files=[],gaps=0)
        for start,style in schedule(end):
            for s in SYMBOLS:
                name = f"{s}-{style.interval}-{start:%Y-%m}.zip"
                path = folder/name
                url = f"{BASE}/{s}/{style.interval}/{name}"
                check = path.with_suffix(".sha256")
                if path.exists() and check.exists():
                    checksum = check.read_text()
                    data = path.read_bytes()
                else:
                    checksum = get(client,url+".CHECKSUM",root).decode().split()[0]
                    data = get(client,url,root)
                if hashlib.sha256(data).hexdigest()!=checksum:
                    raise ValueError(f"Archive checksum failed {name}")
                frame = parse(data,start,style.step)
                if not path.exists() or not check.exists():
                    path.write_bytes(data)
                    check.write_text(checksum)
                gaps = start.days_in_month*1440//style.minutes-len(frame)
                index["files"].append([name,checksum,len(frame)])
                index["gaps"] += gaps
                atomic(root/"progress.json",dict(end=index["end"],files=len(index["files"]),gaps=index["gaps"]))
            print(start.date(),style.interval,flush=True)
        atomic(root/"manifest.json",index)


def roll(bars, step, source):
    if step==source:
        return bars
    grouped = bars.groupby(bars.index//step*step)
    result = grouped.agg(dict(open="first",high="max",low="min",close="last",volume="sum",buy="sum"))
    return result[grouped.size()==step//source]


def load(symbol, root=ROOT):
    index = json.loads((root/"manifest.json").read_text())
    end = pd.Timestamp(index["end"],tz="UTC")
    checks = {name:v for name,v,_ in index["files"]}
    parts = {k:[] for k in STYLES}
    for start,style in schedule(end):
        name = f"{symbol}-{style.interval}-{start:%Y-%m}.zip"
        data = (root/"archive"/name).read_bytes()
        if hashlib.sha256(data).hexdigest()!=checks[name]:
            raise ValueError("Local history changed")
        bars = parse(data,start,style.step)
        for role,target in STYLES.items():
            if target.step>=style.step:
                parts[role].append(roll(bars,target.step,style.step))
    return {r:pd.concat(chunks) for r,chunks in parts.items()}


if __name__=="__main__":
    download()
