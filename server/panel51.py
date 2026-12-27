"""Normalize historical quote flow without mixing assets or filling gaps."""
import hashlib
import io
import math
import zipfile
import pandas as pd

from .archive51 import BTC, EXTRA, MONTHS, ROOT, DESIGN, name
from .contract38 import ROOT as ARENA, TEST, END, HOUR, SYMBOLS, load
from .meta_history import parse
from .phase46 import historical_flow
from .phase48 import prepare, sample
from .rules46 import DAY


def hourly(symbol, folder, months):
    frames, flow = [], {}
    for month in months:
        filename = name(symbol,month)
        raw = (folder/filename).read_bytes()
        if hashlib.sha256(raw).hexdigest() != (folder/(filename+".CHECKSUM")).read_text().split()[0]:
            raise ValueError("Invalid archive "+filename)
        frame = parse(raw,month,HOUR)
        frames.append(frame)
        with zipfile.ZipFile(io.BytesIO(raw)) as z, z.open(filename[:-4]+".csv") as stream:
            fields = pd.read_csv(stream,header=None,usecols=[0,7,10])
        scale = 1000 if month.year>=2025 else 1
        for t,v,b in fields.itertuples(index=False,name=None):
            h = int(t)//scale
            if h%DAY==10*HOUR and h in frame.index and t==h*scale:
                if h in flow or not 0<=b<=v or not 0<v<math.inf:
                    raise ValueError("Invalid quote volumes")
                flow[h] = 2*b-v
    return pd.concat(frames,verify_integrity=True),flow


def inputs(symbol,extra):
    if extra and symbol in (BTC,*EXTRA):
        return hourly(symbol,ROOT,MONTHS)
    if not extra and symbol in SYMBOLS:
        if symbol=="BNBUSDT":
            return hourly(symbol,ARENA,pd.date_range("2022-01","2025-07",freq="MS",tz="UTC"))
        return load(symbol),historical_flow(symbol)
    raise ValueError("Outside study")


def dates(extra):
    if extra:
        start,end = (int(pd.Timestamp(DESIGN[k],tz="UTC").timestamp()*1000) for k in ("start","end"))
    else:
        start,end = TEST,END
    return range(start+12*HOUR,end-DAY,DAY)


def classify(change):
    if change>=DESIGN["threshold"]:
        return "bull"
    if change<=-DESIGN["threshold"]:
        return "bear"
    return "flat"


def panel(symbol,extra):
    frame,flow = inputs(symbol,extra)
    bars = {int(t):(float(o),float(c)) for t,o,c in frame[["open","close"]].itertuples(name=None)}
    hours = prepare(frame)
    rows = []
    for t in dates(extra):
        row = sample(t,bars,flow,hours)
        if row is not None:
            h = t-2*HOUR
            row["market"] = classify(bars[h][1]/bars[h-DESIGN["priorDays"]*DAY][1]-1)
        rows.append(row)
    return rows
