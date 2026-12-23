"""Loopback research dashboard and independent paper test."""
import asyncio
import logging
from logging.handlers import RotatingFileHandler
from contextlib import asynccontextmanager, closing
from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn
from .lab25 import ROOT, run, execution_lock
from .signals25 import depth, open_readonly
from .forward25 import approved, watch, now_ms
from .confirm19 import read


async def monitor(state):
    try:
        result = read(ROOT/"results.json")
        if not result or any(r["passed"] for r in result["rows"]):
            await asyncio.to_thread(run)
            result = read(ROOT/"results.json")
        state.result = result
        await watch(state,result["rows"])
    except Exception:
        logging.exception("Study unavailable")
        state.error = True


@asynccontextmanager
async def lifespan(app):
    with execution_lock(ROOT/"service"):
        app.state.result = app.state.live = None
        app.state.error = False
        task = asyncio.create_task(monitor(app.state))
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.get("/api/lab")
def report(response: Response):
    response.headers["Cache-Control"] = "no-store"
    state = app.state
    passed = [r for r in (state.result or {}).get("rows",[]) if approved(r)]
    journal = []
    if passed and (ROOT/"paper.sqlite").exists():
        with closing(open_readonly(ROOT/"paper.sqlite")) as db:
            journal = [dict(x) for x in db.execute("""SELECT strategy,count(*) AS entries,count(exit) AS closed,
                sum(proceeds-capital) AS pnl FROM trades GROUP BY strategy""")]
    return dict(result=state.result,depth=depth(),error=state.error,journal=journal,passed=len(passed),
                live=state.live is not None and 0<=now_ms()-state.live<=5000)


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    uvicorn.run(app,host="127.0.0.1",port=8788,access_log=False,log_config=None)
