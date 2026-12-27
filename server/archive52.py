"""Predeclared asset transfer check, public hourly archives only."""
import hashlib
import json
import httpx
import pandas as pd

from .archive51 import ROOT as PRIOR, BASE, get, now_ms, execution_lock, name, verify_cutoff

ROOT = PRIOR.parent/"phase52"
HOLDOUT = ("ONTUSDT","RVNUSDT")
MONTHS = tuple(pd.date_range("2023-06","2025-07",freq="MS",tz="UTC"))
DESIGN = dict(version=1,holdout=HOLDOUT,start="2023-07-01",end="2025-08-01",
              base="phase50",annualTarget=.40,lookback=168,top=3,coverage=.9,
              episode="cash to cash including segment close",
              test="Both assets: smaller drawdown than dynamic and <=30%, "
              "positive net after dropping top three winning episodes, "
              "beat passive and dynamic under both costs, positive adjusted paired "
              "lower bounds vs both using Phase 51 block bootstrap. No activation.")
RAW = json.dumps(DESIGN,sort_keys=True)
ID = hashlib.sha256(RAW.encode()).hexdigest()


def register():
    ROOT.mkdir(exist_ok=True,parents=True)
    path = ROOT/"protocol.json"
    if not path.exists():
        with path.open("x",encoding="utf8") as out:
            out.write(RAW)
    if path.read_text(encoding="utf8")!=RAW:
        raise ValueError("Changed protocol")


def download():
    verify_cutoff()
    register()
    with execution_lock(ROOT/"download"), httpx.Client(timeout=25) as client:
        limit = ROOT/"cooldown.json"
        if limit.exists() and json.loads(limit.read_text())>now_ms():
            raise ValueError("Provider cooldown")
        for symbol in HOLDOUT:
            for month in MONTHS:
                filename = name(symbol,month)
                path = ROOT/filename
                url = f"{BASE}/{symbol}/1h/{filename}"
                check = ROOT/(filename+".CHECKSUM")
                if not check.exists():
                    check.write_bytes(get(client,url+".CHECKSUM",ROOT))
                raw = path.read_bytes() if path.exists() else get(client,url,ROOT)
                if hashlib.sha256(raw).hexdigest()!=check.read_text().split()[0]:
                    raise ValueError("Invalid checksum "+filename)
                if not path.exists():
                    path.write_bytes(raw)
            print(symbol,len(MONTHS),flush=True)


if __name__=="__main__":
    download()
