"""Read-only loopback dashboard and gated local paper study."""
import asyncio
import logging
from logging.handlers import RotatingFileHandler
from contextlib import asynccontextmanager, closing
from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn
from .lab26 import ROOT, run, execution_lock, read, promoted
from .forward26 import watch, now_ms, DB
from .strategy_forward import open_readonly


async def monitor(state):
    try:
        state.result = await asyncio.to_thread(run)
        state.audit = read(ROOT/"audit.json")
        await watch(state,state.result)
    except Exception:
        logging.exception("Study unavailable")
        state.error = True


@asynccontextmanager
async def lifespan(app):
    with execution_lock(ROOT/"service"):
        app.state.result = app.state.live = app.state.audit = None
        app.state.error = False
        task = asyncio.create_task(monitor(app.state))
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.get("/api/robustness")
def report(response: Response):
    response.headers["Cache-Control"] = "no-store"
    state = app.state
    passed = promoted(state.result or {})
    journal = []
    if passed and DB.exists():
        with closing(open_readonly(DB)) as db:
            journal = [dict(x) for x in db.execute("""SELECT method,count(*) AS entries,count(exit) AS closed,
                sum(pnl) AS pnl FROM trades GROUP BY method""")]
    return dict(result=state.result,audit=state.audit,error=state.error,journal=journal,passed=passed,
                live=state.live is not None and 0<=now_ms()-state.live<=5000)


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    uvicorn.run(app,host="127.0.0.1",port=8789,access_log=False,log_config=None)
