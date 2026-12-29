"""Loopback-only forward competition. Binance public market data, no trading API."""
import asyncio
from contextlib import asynccontextmanager, closing
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from .book import Book
from .engine import Engine, now_ms
from .market_data.binance import run_binance
from .race98 import Race
from .runtime import execution_lock

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE/"data"/"phase98"


async def observe(race):
    while True:
        try:
            race.tick(now_ms())
            race.failure = False
            await asyncio.sleep(.25)
        except Exception:
            race.failure = True
            logging.exception("Race unavailable")
            await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app):
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"worker"):
        book = Book(ROOT/"race.sqlite3")
        with closing(book.db):
            engine = Engine(book)
            app.state.race = Race(engine,now_ms())
            tasks = [asyncio.create_task(run_binance(engine)),asyncio.create_task(observe(app.state.race))]
            try:
                yield
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.get("/api/race98")
async def report(response:Response,offset:int=Query(0,ge=0,le=10000000)):
    response.headers["Cache-Control"] = "no-store"
    return app.state.race.snapshot(now_ms(),offset)


@app.post("/api/race98/pause")
async def pause(request:Request,paused:bool):
    if (request.headers.get("origin") not in ("http://127.0.0.1:8799","http://localhost:8799")
            or request.headers.get("x-lab")!="98"):
        raise HTTPException(403)
    app.state.race.pause(paused,now_ms())
    return dict(paused=paused)


if (BASE/"web"/"dist").is_dir():
    app.mount("/",StaticFiles(directory=BASE/"web"/"dist",html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    uvicorn.run(app,host="127.0.0.1",port=8799,access_log=False,log_config=None)
