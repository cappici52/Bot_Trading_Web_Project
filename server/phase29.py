"""Read-only loopback BTC study and automatic gated forward worker."""
import asyncio
import logging
from logging.handlers import RotatingFileHandler
from contextlib import asynccontextmanager,closing
from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn
from .study29 import ROOT, run, execution_lock, now_ms
from .forward29 import attempt,DB
from .market_data.binance import retry_delay
from .strategy_forward import open_readonly
from .gaps29 import report


async def monitor(state):
    while True:
        try:
            state.result = await asyncio.to_thread(run)
            state.error = False
            if "future" in state.result["panels"]:
                if not state.result["passed"]:
                    return
                while True:
                    await attempt(state.result)
                    await asyncio.sleep(30)
            await asyncio.sleep(max(30,min(3600,(state.result["plan"]["release"]-now_ms())/1000)))
        except Exception as e:
            logging.exception("BTC report or feed unavailable")
            state.error = True
            response = getattr(e,"response",None)
            delay = 900
            if getattr(response,"status_code",0) in (401,403,418,429,451):
                delay = max(3600,retry_delay(response.headers.get("Retry-After","")))
            await asyncio.sleep(delay)


@asynccontextmanager
async def lifespan(app):
    with execution_lock(ROOT/"service"):
        app.state.result = None
        app.state.error = False
        app.state.gaps = None
        app.state.lock = asyncio.Lock()
        task = asyncio.create_task(monitor(app.state))
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.get("/api/exposure")
def exposure(response: Response):
    response.headers["Cache-Control"] = "no-store"
    rows = []
    if app.state.result and app.state.result["passed"] and DB.exists():
        with closing(open_readonly(DB)) as db:
            rows = [dict(x) for x in db.execute("SELECT rule,event,target,cash,units FROM positions ORDER BY event DESC LIMIT 25")]
    return dict(result=app.state.result,error=app.state.error,journal=rows)


@app.get("/api/gaps")
async def gaps(response: Response):
    response.headers["Cache-Control"] = "no-store"
    async with app.state.lock:
        last = app.state.gaps
        if not last or not 0<=now_ms()-last["at"]<900000:
            app.state.gaps = dict(at=now_ms(),**await asyncio.to_thread(report))
        return app.state.gaps


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    uvicorn.run(app,host="127.0.0.1",port=8792,access_log=False,log_config=None)
