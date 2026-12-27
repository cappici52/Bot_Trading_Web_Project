"""Fixed asset transfer study. Only historical public Binance Spot archives."""
import hashlib
import json
import httpx
import pandas as pd

from .meta_history import ROOT as PRIOR, BASE, get, now_ms, execution_lock
from .edge_history import verify_cutoff

ROOT = PRIOR.parent/"phase51"
EXTRA = ("XRPUSDT","LTCUSDT")
BTC = "BTCUSDT"
MONTHS = tuple(pd.date_range("2019-01","2020-10",freq="MS",tz="UTC"))
MODES = ("trend7","trend14","trailing","mix","dynamic")
DESIGN = dict(version=1,methods=MODES, validation=EXTRA, reference=BTC,
              start="2019-02-01",end="2020-11-01", priorDays=28, threshold=.10,
              coverage=.90, block=28, draws=10000, family=.05, maxDD=.30,
              gates="All 4 reused and 2 transfer assets: >=90% coverage, positive and "
              "beat passive at both costs, DD no worse than passive and <=30%. "
              "Both transfer assets also need positive adjusted lower bounds vs own "
              "passive and BTC. Never auto-start.")


def name(symbol,month):
    return f"{symbol}-1h-{month:%Y-%m}.zip"


def register():
    ROOT.mkdir(exist_ok=True,parents=True)
    path = ROOT/"protocol.json"
    raw = json.dumps(DESIGN,sort_keys=True)
    if not path.exists():
        with path.open("x",encoding="utf8") as f:
            f.write(raw)
    if path.read_text(encoding="utf8")!=raw:
        raise ValueError("Study design changed")


def download():
    verify_cutoff()
    register()
    with execution_lock(ROOT/"download"), httpx.Client(timeout=25) as client:
        limit = ROOT/"cooldown.json"
        if limit.exists() and json.loads(limit.read_text())>now_ms():
            raise ValueError("Provider cooldown")
        for symbol in (BTC,*EXTRA):
            for month in MONTHS:
                filename = name(symbol,month)
                url = f"{BASE}/{symbol}/1h/{filename}"
                path = ROOT/filename
                check = ROOT/(filename+".CHECKSUM")
                if not check.exists():
                    check.write_bytes(get(client,url+".CHECKSUM",ROOT))
                raw = path.read_bytes() if path.exists() else get(client,url,ROOT)
                if hashlib.sha256(raw).hexdigest()!=check.read_text().split()[0]:
                    raise ValueError("Checksum mismatch "+filename)
                if not path.exists():
                    path.write_bytes(raw)
            print(symbol,len(MONTHS),flush=True)


if __name__=="__main__":
    download()
