"""Local research only. No route for orders."""
import asyncio
from contextlib import asynccontextmanager
import logging
from logging.handlers import RotatingFileHandler
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from . import phase69, phase91, phase93
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn
from .runtime import execution_lock
from .live35 import ROOT,monitor,router


@asynccontextmanager
async def lifespan(app):
    with execution_lock(ROOT/"service"):
        task = asyncio.create_task(monitor(app))
        audit = asyncio.create_task(phase69.monitor())
        recovery = asyncio.create_task(phase91.monitor())
        comparison = asyncio.create_task(phase93.monitor())
        try:
            yield
        finally:
            task.cancel()
            audit.cancel()
            recovery.cancel()
            comparison.cancel()
            await asyncio.gather(task,audit,recovery,comparison,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])
app.include_router(router)


@app.get("/api/comparison93")
def comparison_report():
    if not phase93.REPORT.is_file():
        return JSONResponse({"detail":"Comparison unavailable"},status_code=503)
    return FileResponse(phase93.REPORT,headers={"Cache-Control":"no-store"})


@app.get("/api/recovery91")
def recovery_report():
    if not phase91.REPORT.is_file():
        return JSONResponse({"detail":"Recovery unavailable"},status_code=503)
    return FileResponse(phase91.REPORT,headers={"Cache-Control":"no-store"})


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
