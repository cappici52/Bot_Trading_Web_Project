"""Read-only development comparison. No trading workers."""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from .confirm19 import read
from .audit22 import ROOT

app = FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.get("/api/portfolios")
def portfolios():
    return read(ROOT/"report.json")


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    uvicorn.run(app,host="127.0.0.1",port=8785,access_log=False,log_config=None)
