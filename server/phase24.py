"""Local research service with no order interface."""
import asyncio
import json
import logging
import time
import shutil
import sqlite3
from contextlib import asynccontextmanager, closing
from logging.handlers import RotatingFileHandler
from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from websockets.asyncio.client import connect
import uvicorn

from .catalog24 import discover, ROOT, WS, read, DAY
from .archive24 import execution_lock
from .pool24 import run
from .rank24 import rank

BOOK = ROOT/"depth.sqlite"


def now():
    return time.time_ns()//1000000


def save(rows, at, path=BOOK):
    if shutil.disk_usage(path.parent).free < 512*1024**2:
        raise OSError("Low disk")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("create table if not exists samples(at integer,s text,levels text,primary key(at,s))")
        db.execute("delete from samples where at<?",(at-7*DAY,))
        if path.stat().st_size < 384*1024**2 or db.execute("pragma freelist_count").fetchone()[0]>32:
            db.executemany("insert or ignore into samples values(?,?,?)",rows)
        else:
            raise OSError("Storage limit")


async def collect(state):
    delay = 3
    catalog = None
    while True:
        try:
            if not catalog or not 0 <= now()-catalog["at"] < DAY:
                catalog = await asyncio.to_thread(discover)
                state.catalog = catalog
            symbols = catalog["symbols"]
            if not symbols:
                catalog = None
                await asyncio.sleep(900)
                continue
            channels = "/".join(s.lower()+"@"+k for s in symbols for k in ("ticker","depth10"))
            async with connect(WS+"?streams="+channels,open_timeout=15,close_timeout=3) as ws:
                start = now()
                last = start-55000
                while 0 <= now()-start < 12*3600000 and now()-catalog["at"] < DAY:
                    msg = json.loads(await asyncio.wait_for(ws.recv(),15))
                    at = now()
                    s,k = msg["stream"].split("@")
                    if s.upper() in symbols and k in ("ticker","depth10"):
                        state.live[s.upper(),k] = at,msg["data"]
                    if at-start>60000:
                        delay = 3
                    if at-last>=60000:
                        last = at
                        samples = [(t,s,json.dumps(y,separators=(",",":"))) for (s,k),(t,y) in state.live.items()
                                   if k=="depth10" and 0<=at-t<=2500]
                        try:
                            await asyncio.to_thread(save,samples,at)
                            state.saved = at if samples else None
                        except (sqlite3.Error,OSError):
                            logging.exception("Depth storage unavailable")
                            state.saved = None
        except Exception as e:
            logging.exception("Feed unavailable")
            response = getattr(e,"response",None)
            if getattr(response,"status_code",0) in (401,403,418,429,451):
                from .catalog24 import retry_delay
                delay = max(3600,retry_delay(response.headers.get("Retry-After","")))
        finally:
            state.live.clear()
        await asyncio.sleep(delay)
        delay = min(delay*2,300)


async def history(state):
    while True:
        try:
            await asyncio.to_thread(run)
            state.study = read(ROOT/"study.json")
            state.audit = read(ROOT/"audit.json")
            return
        except Exception:
            logging.exception("Research unavailable")
            await asyncio.sleep(1800)


@asynccontextmanager
async def lifespan(app):
    with execution_lock(ROOT/"service"):
        state = app.state
        state.catalog,state.live,state.saved = {},{},None
        state.study = read(ROOT/"study.json")
        state.audit = read(ROOT/"audit.json")
        jobs = [asyncio.create_task(fn(state)) for fn in (collect,history)]
        try:
            yield
        finally:
            for job in jobs:
                job.cancel()
            await asyncio.gather(*jobs,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.get("/api/scanner")
async def report(response: Response):
    response.headers["Cache-Control"] = "no-store"
    state = app.state
    at = now()
    rows = []
    for s in state.catalog.get("symbols",[]):
        try:
            x = rank(s,state.live.get((s,"ticker")),state.live.get((s,"depth10")),at)
            if x:
                rows.append(x)
        except (KeyError,IndexError,TypeError,ValueError,OverflowError):
            continue
    return dict(catalog=state.catalog,rows=sorted(rows,key=lambda r:-r["score"]),
                study=state.study,audit=state.audit,saved=state.saved,at=at)


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    uvicorn.run(app,host="127.0.0.1",port=8787,access_log=False,log_config=None)
