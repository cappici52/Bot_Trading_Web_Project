"""Read-only local research dashboard. The only writes are separate depth observations."""
import asyncio
import json
import logging
import sqlite3
from contextlib import asynccontextmanager, closing
from logging.handlers import RotatingFileHandler

import httpx
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .engine import now_ms
from .horizons import ROOT as ARENA
from .meta_features import record_depth
from .meta_history import ROOT
from .runtime import execution_lock
from .strategy_forward import open_readonly


def read(path):
    if path.is_file():
        return json.loads(path.read_text(encoding="utf8"))
    return None


def snapshot(root=ROOT,arena=ARENA):
    depth = []
    if (root/"depth.sqlite3").is_file():
        with closing(open_readonly(root/"depth.sqlite3")) as db:
            depth = [dict(row) for row in db.execute("SELECT symbol,count(*) AS samples,max(at) AS last "
                                                     "FROM depth GROUP BY symbol ORDER BY symbol")]
    manifest = read(root/"manifest.json")
    reports,previous = {},{}
    for role in "ABCDE":
        paths = sorted(root.glob(f"report-{role}-*.json"),reverse=True)
        if paths:
            reports[role] = read(paths[0])
        previous[role] = read(paths[1]) if len(paths)>1 else None
    return dict(at=now_ms(),reports=reports,previous=previous,depth=depth,hardware=read(root/"hardware.json"),
                pilot={r:read(arena/r/"latest.json") for r in "ABCDE"},
                archive=read(root/"progress.json"),bars=sum(f[2] for f in manifest["files"]) if manifest else None)


async def collect(root):
    async with httpx.AsyncClient(trust_env=False,timeout=3) as client:
        while True:
            try:
                response = await client.get("http://127.0.0.1:8779/api/horizons")
                response.raise_for_status()
                record_depth(response.json(),now_ms(),root)
            except (httpx.HTTPError,ValueError,KeyError,TypeError):
                # Do not impute depth if Phase 16 is offline.
                pass
            except sqlite3.Error:
                logging.exception("Depth recording unavailable")
            await asyncio.sleep(10)


@asynccontextmanager
async def lifespan(app):
    with execution_lock(ROOT/"dashboard"):
        task = asyncio.create_task(collect(ROOT))
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.get("/api/meta")
def report():
    return snapshot()


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    logging.getLogger("httpx").setLevel(logging.WARNING)
    uvicorn.run(app,host="127.0.0.1",port=8780,access_log=False,log_config=None)
