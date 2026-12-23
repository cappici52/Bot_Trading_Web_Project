"""Read-only research UI. Evaluate the frozen protocol after its release date."""
import asyncio
import logging
from contextlib import asynccontextmanager
from logging.handlers import RotatingFileHandler
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from .seal23 import check,ROOT,read,execution_lock


async def monitor(app):
    while True:
        try:
            plan,final = await asyncio.to_thread(check)
            app.state.status = dict(plan=plan,final=final,error=False)
            if final:
                return
        except Exception:
            logging.exception("Frozen evaluation unavailable")
            app.state.status = dict(error=True)
        await asyncio.sleep(300)


@asynccontextmanager
async def lifespan(app):
    with execution_lock(ROOT/"service"):
        app.state.status = {}
        task = asyncio.create_task(monitor(app))
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.get("/api/allocation")
async def report():
    return dict(study=read(ROOT/"study.json"),**app.state.status)


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    uvicorn.run(app,host="127.0.0.1",port=8786,access_log=False,log_config=None)
