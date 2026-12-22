"""Loopback-only research report and scheduled confirmation."""
import asyncio
from contextlib import asynccontextmanager, closing
import logging
from logging.handlers import RotatingFileHandler

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from .confirm19 import check, read
from .engine import now_ms
from .pressure19 import observe
from .research19 import ROOT, ROLES, execution_lock, open_readonly


async def refresh(app):
    while True:
        try:
            plan,final = await asyncio.to_thread(check)
            app.state.report.update(plan=plan,final=final,error=False)
        except Exception:
            logging.exception("Confirmation unavailable")
            app.state.report.update(error=True)
        try:
            rows = await asyncio.to_thread(observe,now_ms())
            app.state.report.update(flow=rows)
        except Exception:
            logging.exception("Flow unavailable")
            app.state.report.update(flow=[])
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(app):
    with execution_lock(ROOT/"service"):
        research = read(ROOT/"research.json")
        if not research:
            raise RuntimeError("Run server.research19 and server.filter19 first")
        app.state.report = dict(research=research,flow=[],error=False)
        task = asyncio.create_task(refresh(app))
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.get("/api/research")
async def report():
    return app.state.report


@app.get("/api/trades/{role}")
def trades(role:str,offset:int=Query(0,ge=0),cause:str=""):
    if role not in tuple(ROLES) or cause not in ("","weak","giveback","cost","win"):
        raise HTTPException(404)
    with closing(open_readonly(ROOT/"development.sqlite3")) as db:
        return [dict(row) for row in db.execute(f'SELECT symbol,at,exit,reason,gross,net,mfe,mae,cause FROM "{role}" '
                "WHERE baseline=1 AND (?='' OR cause=?) ORDER BY at DESC,symbol LIMIT 20 OFFSET ?",(cause,cause,offset))]


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    uvicorn.run(app,host="127.0.0.1",port=8782,access_log=False,log_config=None)
