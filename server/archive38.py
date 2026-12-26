"""Offline inputs for the isolated Phase 38 strategy runner."""
import hashlib
import json
from contextlib import closing
import httpx
import pandas as pd

from .contract38 import ROOT, FIRST, END, HOUR, DIGEST, load
from .edge_history import ROOT as HISTORY, frames, open_readonly, verify_cutoff
from .meta_history import BASE, get, now_ms, parse
from .runtime import execution_lock

EXTRA = "BNBUSDT"
COMMUNITY = "https://raw.githubusercontent.com/freqtrade/freqtrade-strategies/main/user_data/strategies/Strategy001.py"


def extra(client):
    parts = []
    for month in pd.date_range("2022-01", "2025-07", freq="MS", tz="UTC"):
        name = f"{EXTRA}-1h-{month:%Y-%m}.zip"
        url = f"{BASE}/{EXTRA}/1h/{name}"
        path = ROOT / name
        check = ROOT / (name+".CHECKSUM")
        if not check.exists():
            check.write_bytes(get(client, url+".CHECKSUM", ROOT))
        raw = path.read_bytes() if path.exists() else get(client, url, ROOT)
        if hashlib.sha256(raw).hexdigest() != check.read_text().split()[0]:
            raise ValueError("Checksum mismatch "+name)
        parts.append(parse(raw, month, HOUR))
        if not path.exists():
            path.write_bytes(raw)
    return pd.concat(parts)


def prepare():
    ROOT.mkdir(exist_ok=True, parents=True)
    verify_cutoff()
    with execution_lock(ROOT/"prepare"), httpx.Client(timeout=30) as client:
        limit = ROOT/"cooldown.json"
        if limit.exists() and json.loads(limit.read_text()) > now_ms():
            raise RuntimeError("Provider cooldown")
        code = ROOT/"Strategy001.py"
        raw = code.read_bytes() if code.exists() else get(client, COMMUNITY, ROOT)
        if hashlib.sha256(raw).hexdigest() != DIGEST:
            raise ValueError("Community strategy changed. Review before use.")
        if not code.exists():
            code.write_bytes(raw)
        with closing(open_readonly(HISTORY/"history.sqlite3")) as db:
            data = frames(db, "D")
        data[EXTRA] = extra(client)
        for symbol, x in data.items():
            x = x.loc[FIRST:END-1]
            print(symbol, len(x), flush=True)
            x.to_csv(ROOT/(symbol+".csv"), index_label="t")
            load(symbol)


if __name__ == "__main__":
    prepare()
