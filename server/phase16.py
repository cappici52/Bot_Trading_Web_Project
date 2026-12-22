"""Loopback-only Phase 16 service. Run with python -m server.phase16."""
import asyncio
import logging
from contextlib import ExitStack, asynccontextmanager
from logging.handlers import RotatingFileHandler

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .engine import now_ms
from .horizon_clock import audit
from .horizon_plans import Arena
from .horizon_report import review, snapshot
from .horizon_review import checkpoints, monitor_models, retrain
from .horizon_scan import refresh
from .horizons import ROOT
from .market_data.binance import run_binance
from .runtime import execution_lock


async def repeat(arena, state, key, seconds, job):
    while True:
        try:
            if key=="execution":
                arena.step()
                state["heartbeat"] = now_ms()
            else:
                result = await asyncio.to_thread(job)
                if key=="scan":
                    arena.scan = result
                else:
                    state[key] = result
            state["workers"][key] = True
        except Exception:
            logging.exception("Phase 16 %s unavailable",key)
            state["workers"][key] = False
            if key=="execution":
                arena.halt(True)
            await asyncio.sleep(30)
        await asyncio.sleep(seconds)


def create_app(root=ROOT, live=True):
    state = {"workers":{}}

    @asynccontextmanager
    async def lifespan(app):
        with execution_lock(root/"feed.sqlite3"), ExitStack() as stack:
            arena = app.state.arena = Arena(root,stack)
            tasks = []
            if live:
                jobs = [
                    ("execution",.35,None),
                    ("scan",3,lambda:refresh(root,arena.scan)),
                    ("review",15,lambda:review(root,now_ms())),
                    ("history",60,lambda:audit(root)),
                    ("checks",60,lambda:checkpoints(root)),
                    ("models",20,lambda:monitor_models(root,arena.scan)),
                    ("training",300,lambda:retrain(root,arena.scan)),
                ]
                tasks = [asyncio.create_task(repeat(arena,state,*job)) for job in jobs]
                tasks.append(asyncio.create_task(run_binance(arena.source)))
            try:
                yield
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks,return_exceptions=True)

    app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=["127.0.0.1","localhost"])

    @app.get("/api/horizons")
    async def report():
        return snapshot(app.state.arena,state,now_ms())

    @app.post("/api/horizons/{command}")
    async def control(command: str, request: Request):
        if (request.headers.get("origin")!=f"http://{request.headers['host']}" or
                request.headers.get("x-paper-desk")!="phase16" or command not in ("halt","resume")):
            raise HTTPException(403,"Local control only")
        arena = app.state.arena
        arena.halt(command=="halt")
        arena.plans.clear()
        return {"halted":arena.source.halted}

    dist = ROOT.parents[1]/"web"/"dist"
    if dist.is_dir():
        app.mount("/",StaticFiles(directory=dist,html=True))
    return app


def start():
    ROOT.mkdir(parents=True,exist_ok=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    logging.getLogger("httpx").setLevel(logging.WARNING)
    uvicorn.run(create_app(),host="127.0.0.1",port=8779,log_config=None,access_log=False)


if __name__=="__main__":
    start()
