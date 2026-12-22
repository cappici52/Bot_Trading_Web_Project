"""Cost research only. No execution endpoints or paper ledger."""
import asyncio
from contextlib import asynccontextmanager, closing
import logging
from logging.handlers import RotatingFileHandler

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from .audit20 import ROOT, open_readonly
from .confirm19 import read
from .engine import now_ms
from .league import SOURCE, open_book
from .market_data.binance import run_binance
from .probes20 import Observer, report
from .runtime import execution_lock
from .spread20 import observed


def measurements(path):
    at = now_ms()
    with closing(open_readonly(path)) as db:
        return dict(at=at,probes=report(db,at),spreads=observed(at))


async def refresh(app,path):
    while True:
        try:
            app.state.data = await asyncio.to_thread(measurements,path)
        except Exception:
            app.state.data = None
            logging.exception("Measurements unavailable")
        await asyncio.sleep(15)


@asynccontextmanager
async def lifespan(app):
    path = ROOT/"observations.sqlite3"
    with execution_lock(path), open_book(path) as book:
        app.state.study = read(ROOT/"study.json")
        if not app.state.study:
            raise RuntimeError("Run server.gate20 first")
        app.state.data = None
        app.state.engine = Observer(book)
        tasks = [asyncio.create_task(run_binance(app.state.engine)),asyncio.create_task(refresh(app,path))]
        try:
            yield
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.get("/api/costs")
async def costs():
    engine = app.state.engine
    return dict(study=app.state.study,measurements=app.state.data,
                connected=engine.feeds.get(SOURCE)=="Connected" and any(
                    engine.quote(s,now_ms()) is not None for s in engine.pending))


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    logging.getLogger("httpx").setLevel(logging.WARNING)
    uvicorn.run(app,host="127.0.0.1",port=8783,access_log=False,log_config=None)
