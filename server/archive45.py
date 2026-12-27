"""Optional, manual downloads for a fixed research period only."""
import csv
from datetime import date, timedelta
import hashlib
import io
import json
import math
import zipfile

import httpx

from .meta_history import ROOT as HISTORY, atomic, execution_lock, get, now_ms

ROOT = HISTORY.parent/"phase45"
DAYS = tuple(date(2022, 7, 2)+timedelta(weeks=i) for i in range(103))
BASE = "https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/"
FEAR = "https://api.alternative.me/fng/?limit=0&format=json"


def metrics(data, sha, day):
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError("Checksum mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        name = f"BTCUSDT-metrics-{day}.csv"
        if z.namelist() != [name] or z.getinfo(name).file_size > 2_000_000:
            raise ValueError("Unexpected archive")
        rows = csv.DictReader(io.StringIO(z.read(name).decode()))
        points = {}
        for row in rows:
            stamp = row["create_time"]
            if stamp in (f"{day} 01:00:00", f"{day} 23:00:00"):
                if row["symbol"] != "BTCUSDT" or stamp in points:
                    raise ValueError("Invalid observation")
                points[stamp] = float(row["sum_open_interest"]), float(row["count_long_short_ratio"])
    first, last = (points[f"{day} {hour}:00:00"] for hour in ("01", "23"))
    if not all(0 < v < math.inf for v in (*first, *last)):
        raise ValueError("Invalid metrics")
    return dict(oi=last[0]/first[0]-1, ratio=last[1], sha=sha)


def sentiment(data):
    wanted = {(d-date(1970, 1, 1)).days*86400: str(d) for d in DAYS}
    result = {}
    for item in json.loads(data)["data"]:
        day = wanted.get(int(item["timestamp"]))
        if day:
            value = int(item["value"])
            if not 0 <= value <= 100 or day in result:
                raise ValueError("Invalid index")
            result[day] = value
    if not result:
        raise ValueError("No dates")
    return result


def download():
    ROOT.mkdir(exist_ok=True, parents=True)
    with execution_lock(ROOT/"fetch"), httpx.Client(timeout=20) as client:
        limit = ROOT/"cooldown.json"
        if limit.exists() and json.loads(limit.read_text()) > now_ms():
            raise ValueError("Provider cooldown")
        path = ROOT/"fear.json"
        if not path.exists():
            try:
                atomic(path, sentiment(get(client, FEAR, ROOT)))
            except (httpx.HTTPError, ValueError, TypeError, KeyError) as e:
                print("Alternative.me unavailable", str(e)[:120], flush=True)
                if limit.exists() and json.loads(limit.read_text()) > now_ms():
                    return
        for day in DAYS:
            path = ROOT/f"{day}.json"
            if path.exists():
                continue
            url = BASE+f"BTCUSDT-metrics-{day}.zip"
            try:
                digest = get(client, url+".CHECKSUM", ROOT).decode().split()[0]
                atomic(path, metrics(get(client, url, ROOT), digest, day))
            except httpx.HTTPStatusError as e:
                print(day, e.response.status_code, flush=True)
                if e.response.status_code != 404:
                    break
            except (ValueError, IndexError, TypeError, KeyError, zipfile.BadZipFile, httpx.HTTPError) as e:
                print(day, str(e)[:100], flush=True)
                break


if __name__ == "__main__":
    download()
