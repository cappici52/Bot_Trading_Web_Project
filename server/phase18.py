"""Loopback-only Phase 18 service. Run with python -m server.phase18."""
import asyncio
import logging
from contextlib import ExitStack, asynccontextmanager
from logging.handlers import RotatingFileHandler

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .edge_flow import Flow
from .edge_forward import Pilots, enroll, scan
from .edge_history import ROOT
from .engine import now_ms
from .market_data.binance import run_binance
from .phase17 import read
from .runtime import execution_lock


async def worker(arena,flow,signals):
    sampled = 0
    while True:
        try:
            if signals:
                arena.signals = await asyncio.to_thread(scan,arena.root,arena.candidates,arena.signals)
            else:
                at = now_ms()
                if arena.arms:
                    arena.step(at)
                if at-sampled>=5000:
                    flow.sample(arena.source,at)
                    sampled = at
        except Exception:
            logging.exception("Phase 18 worker unavailable")
            if not signals:
                arena.halt(True)
            await asyncio.sleep(30)
        await asyncio.sleep(3 if signals else .4)


def create_app(root=ROOT,live=True):
    @asynccontextmanager
    async def lifespan(app):
        with execution_lock(root/"dashboard"), ExitStack() as stack:
            candidates,app.state.results = enroll(root)
            arena = app.state.arena = Pilots(root/"forward",stack,candidates)
            flow = app.state.flow = Flow(arena.db)
            app.state.audit = read(root/"audit.json")
            tasks = []
            if live:
                tasks = [asyncio.create_task(run_binance(arena.source)),asyncio.create_task(worker(arena,flow,False))]
                if candidates:
                    tasks.append(asyncio.create_task(worker(arena,flow,True)))
            try:
                yield
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks,return_exceptions=True)

    app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=["127.0.0.1","localhost"])

    @app.get("/api/edge")
    async def report():
        arena,at = app.state.arena,now_ms()
        return dict(at=at,results=app.state.results,audit=app.state.audit,halted=arena.source.halted,
                    flow=app.state.flow.status(arena.source,at),
                    pilots=[dict(name=k,equity=arena.equity(k,at),positions=len(a.paper.positions()),
                                 orders=len(a.paper.open_orders())) for k,a in arena.arms.items()])

    @app.post("/api/edge/{command}")
    async def control(command: str, request: Request):
        if (request.headers.get("origin")!=f"http://{request.headers['host']}" or
                request.headers.get("x-paper-desk")!="phase18" or command not in ("halt","resume")):
            raise HTTPException(403,"Local control only")
        arena = app.state.arena
        arena.halt(command=="halt")
        arena.since = now_ms()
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
    uvicorn.run(create_app(),host="127.0.0.1",port=8781,log_config=None,access_log=False)


if __name__=="__main__":
    start()
