"""Local research only. No route for orders."""
import asyncio
from contextlib import asynccontextmanager
import logging
from logging.handlers import RotatingFileHandler
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from . import phase69
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn
from .runtime import execution_lock
from .live35 import ROOT,monitor,router


@asynccontextmanager
async def lifespan(app):
    with execution_lock(ROOT/"service"):
        task = asyncio.create_task(monitor(app))
        audit = asyncio.create_task(phase69.monitor())
        try:
            yield
        finally:
            task.cancel()
            audit.cancel()
            await asyncio.gather(task,audit,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])
app.include_router(router)


@app.get("/audit69.json")
def diagnostic():
    if not phase69.FILE.is_file():
        return JSONResponse({"detail":"Audit unavailable"},status_code=503)
    return FileResponse(phase69.FILE,headers={"Cache-Control":"no-store"})


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    uvicorn.run(app,host="127.0.0.1",port=8798,access_log=False,log_config=None)
