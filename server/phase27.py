"""Read-only loopback dashboard for historical portfolio comparisons."""
import asyncio
import logging
from logging.handlers import RotatingFileHandler
from contextlib import asynccontextmanager
from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn
from .study27 import ROOT, run, execution_lock


async def monitor(state):
    try:
        state.result = await asyncio.to_thread(run)
    except Exception:
        logging.exception("Study unavailable")
        state.error = True


@asynccontextmanager
async def lifespan(app):
    with execution_lock(ROOT/"service"):
        app.state.result = None
        app.state.error = False
        task = asyncio.create_task(monitor(app.state))
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.get("/api/rotation")
def report(response: Response):
    response.headers["Cache-Control"] = "no-store"
    return dict(result=app.state.result,error=app.state.error)


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    uvicorn.run(app,host="127.0.0.1",port=8790,access_log=False,log_config=None)
