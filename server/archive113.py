"""Fixed additional spot universe. Only public, checksummed monthly archives."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import threading
import time

import httpx
import pandas as pd

from .archive108 import TICKS as PREVIOUS
from .inputs112 import frozen
from .freeze112 import FOLDER
from .meta_history import BASE, atomic, execution_lock, now_ms, retry_delay

ROOT = FOLDER.parent / "phase113"
# Fixed research price precision, not current exchange filters.
UNIVERSE = """
ZIL6 BAT4 DASH2 XTZ4 IOTA4 BNT4 TWT4 ZRX4 COMP2 MKR1
YFI0 SUSHI3 1INCH4 ENJ5 HOT7 IOST6 QTUM3 ICX4 ONT4 RVN5
DUSK5 DENT7 CVC4 LRC4 KAVA4 DGB6 ZEN2 HBAR5 COTI5 STX4
KNC4 RLC4 BAL3 STORJ4 SKL5 CELR5 ANKR5 BAND4 RSR6 NKN5
CAKE3 MASK3 UMA3 AUDIO4 REN5 SXP4 OCEAN4 ALICE3 TLM5 CHR4
DODO4 BAKE4 ILV2 YGG4 DYDX3 C984 PEOPLE5 LPT3 FLM4 RAY3
ROSE5 OGN5 ONE5 LINA6 CTSI4 AR3 MINA4 CELO4 CFX4 KLAY4
BEL4 WOO4 JASMY6 SHIB8 ACH5 STG4 SFP4 VTHO7 XVS3 ALPHA5
ASTR5 IOTX5 BICO4 GMT4 APE4 SSV2 MAGIC4 API33 GTC3 MTL4
TRB2 KDA4 LQTY4 GMX2 BLUR4 WLD3 PEPE8 FLOKI8 RNDR3 LUNC8
""".split()
TICKS = {v[:-1]+"USDT": 10.**-int(v[-1]) for v in UNIVERSE}
MONTHS = pd.date_range("2022-01-01", "2025-07-01", freq="MS", tz="UTC")


def register():
    if len(TICKS) != 100 or set(PREVIOUS).intersection(TICKS):
        raise ValueError("Invalid expansion")
    lock = frozen()
    signature = hashlib.sha256(json.dumps(lock, sort_keys=True).encode()).hexdigest()
    prior = json.loads((FOLDER/"report.json").read_text())
    if prior["signature"] != signature:
        raise ValueError("Phase 112 signature mismatch")
    plan = dict(version=1, signature=signature, ticks=TICKS, start="2023-01", end="2025-07",
                archiveStart="2022-01", rules=lock["plan"]["rules"], scales=lock["plan"]["scales"])
    (ROOT/"archive").mkdir(parents=True, exist_ok=True)
    path = ROOT/"protocol.json"
    if not path.exists():
        atomic(path, plan)
    if json.loads(path.read_text()) != plan:
        raise ValueError("Phase 113 protocol mismatch")
    return plan


def location(s, m):
    return ROOT/"archive"/f"{s}-1m-{m:%Y-%m}.zip"


def download():
    register()
    stop = threading.Event()
    guard = threading.Lock()
    limit = ROOT/"cooldown.json"
    with execution_lock(ROOT/"download"), httpx.Client(timeout=50, limits=httpx.Limits(max_connections=8)) as client:
        def read(url):
            for attempt in range(5):
                with guard:
                    if stop.is_set() or (limit.exists() and json.loads(limit.read_text()) > now_ms()):
                        raise RuntimeError("Download stopped or in cooldown")
                time.sleep(.20)
                try:
                    response = client.get(url)
                    if response.status_code in (401, 403, 418, 429, 451):
                        with guard:
                            stop.set()
                            wait = max(900 if response.status_code == 429 else 86400,
                                       retry_delay(response.headers.get("Retry-After", "")))
                            atomic(limit, now_ms()+wait*1000)
                    response.raise_for_status()
                    return response.content
                except httpx.HTTPStatusError as error:
                    if error.response.status_code < 500 or attempt == 4:
                        raise
                except httpx.TransportError:
                    if attempt == 4:
                        raise
                time.sleep(2**(attempt+1))

        def fetch(s):
            try:
                ready = ROOT/(s+".ready")
                if ready.exists():
                    return
                missing = []
                for m in MONTHS:
                    path = location(s, m)
                    digest = path.with_suffix(".sha256")
                    if path.exists() and digest.exists():
                        if hashlib.sha256(path.read_bytes()).hexdigest() == digest.read_text():
                            continue
                    url = f"{BASE}/{s}/1m/{path.name}"
                    try:
                        expected = read(url+".CHECKSUM").decode().split()[0]
                        raw = read(url)
                    except httpx.HTTPStatusError as ex:
                        if ex.response.status_code != 404:
                            raise
                        missing.append(m.strftime("%Y-%m"))
                        continue
                    if hashlib.sha256(raw).hexdigest() != expected:
                        raise ValueError(path.name)
                    digest.write_text(expected)
                    tmp = path.with_suffix(".part")
                    tmp.write_bytes(raw)
                    tmp.replace(path)
                atomic(ready, missing)
                print(s, len(MONTHS)-len(missing), flush=True)
            except Exception:
                stop.set()
                raise

        with ThreadPoolExecutor(8) as pool:
            list(pool.map(fetch, TICKS))


if __name__ == "__main__":
    download()
