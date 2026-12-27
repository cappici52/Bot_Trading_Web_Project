"""Read-only loopback dashboard for local research and service status."""
import asyncio
import logging
from logging.handlers import RotatingFileHandler
from contextlib import asynccontextmanager
from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn
from .study28 import ROOT, run, execution_lock
from .catalog28 import collect, persist
from .insights28 import analyze
from .health28 import health, now_ms
from .news34 import monitor as news_monitor
from .hub36 import overview
from .forward37 import monitor37
from .phase46 import monitor46, report as report46
from .phase60 import monitor60
from .phase62 import monitor62


def research():
    rows,issues = collect()
    data = dict(rows=persist(rows),issues=issues,at=now_ms())
    for key,job in (("analysis",analyze),("study",run)):
        try:
            data[key] = job()
        except Exception:
            logging.exception("Unavailable %s",key)
            issues.append(key)
    return data


@asynccontextmanager
async def lifespan(app):
    with execution_lock(ROOT/"service"):
        app.state.cache = {}
        app.state.lock = {key:asyncio.Lock() for key in ("health","research","scalp","news","overview","intel")}
        task = asyncio.create_task(news_monitor())
        app.state.forward37 = None
        forward = asyncio.create_task(monitor37(app.state))
        app.state.phase46 = None
        regime = asyncio.create_task(monitor46(app.state))
        app.state.phase60 = None
        weekly = asyncio.create_task(monitor60(app.state))
        app.state.phase62 = None
        scanner = asyncio.create_task(monitor62(app.state))
        try:
            yield
        finally:
            task.cancel()
            forward.cancel()
            regime.cancel()
            weekly.cancel()
            scanner.cancel()
            await asyncio.gather(task,forward,regime,weekly,scanner,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


async def cached(key,response,ttl):
    response.headers["Cache-Control"] = "no-store"
    state = app.state
    async with state.lock[key]:
        prior = state.cache.get(key)
        if not prior or not 0<=now_ms()-prior["at"]<ttl:
            if key=="health":
                state.cache[key] = await health()
            elif key=="overview":
                state.cache[key] = await overview()
            elif key=="intel":
                from .intel45 import report as intel
                state.cache[key] = await asyncio.to_thread(intel)
            elif key=="news":
                from .impact34 import report as news
                state.cache[key] = await asyncio.to_thread(news)
            else:
                from .scalp33 import report
                state.cache[key] = await asyncio.to_thread(report if key=="scalp" else research)
        return state.cache[key]


@app.get("/api/overview")
async def dashboard(response: Response):
    return await cached("overview",response,4000)


@app.get("/api/center")
async def center(response: Response):
    return await cached("research",response,300000)


@app.get("/api/swing")
def swing(response: Response):
    from .accounts31 import report
    response.headers["Cache-Control"] = "no-store"
    return report()


@app.get("/api/day32")
def day32(response: Response):
    import sqlite3
    from fastapi import HTTPException
    from .day32 import run as day_report
    response.headers["Cache-Control"] = "no-store"
    try:
        return day_report()
    except (sqlite3.Error, OSError, ValueError, KeyError, RuntimeError) as exc:
        logging.exception("Day trading archive unavailable")
        raise HTTPException(503, "Day trading archive unavailable") from exc


@app.get("/api/arena38")
def arena38(response: Response):
    import json
    from fastapi import HTTPException
    from .contract38 import ROOT as directory
    response.headers["Cache-Control"] = "no-store"
    try:
        data = json.loads((directory/"arena.json").read_text(encoding="utf8"))
        if data["version"] != 1 or sorted(r["key"] for r in data["rows"]) != list("ABCDEF"):
            raise ValueError("Incomplete ranking")
        return data
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Phase 38 results unavailable") from exc


@app.get("/api/allocation39")
def allocation39(response: Response):
    import json
    from fastapi import HTTPException
    from .allocation39 import ROOT as directory, RULES
    response.headers["Cache-Control"] = "no-store"
    try:
        data = json.loads((directory/"comparison.json").read_text(encoding="utf8"))
        if (data["version"] != 1 or tuple(r["key"] for r in data["daily"]["rows"]) != RULES
                or [r["key"] for r in data["five"]["rows"]] != ["hold","sample","community"]):
            raise ValueError("Incomplete comparison")
        return data
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Phase 39 results unavailable") from exc


@app.get("/api/exits40")
def exits40(response: Response):
    import json
    from fastapi import HTTPException
    from .exits40 import REPORT, ENTRIES, EXITS
    response.headers["Cache-Control"] = "no-store"
    try:
        data = json.loads(REPORT.read_text(encoding="utf8"))
        if (data["version"] != 1 or tuple(g["key"] for g in data["groups"]) != ENTRIES
                or any(tuple(r["key"] for r in g["rows"]) != EXITS for g in data["groups"])):
            raise ValueError("Incomplete paired comparison")
        return data
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Phase 40 results unavailable") from exc


@app.get("/api/rotation41")
def rotation41(response: Response):
    import json
    from fastapi import HTTPException
    from .selection41 import REPORT
    response.headers["Cache-Control"] = "no-store"
    try:
        data = json.loads(REPORT.read_text(encoding="utf8"))
        expected = [(p,k) for p in ("weekly","monthly") for k in range(1,6)]
        if (data["version"] != 1 or [(r["period"],r["k"]) for r in data["rows"]] != expected
                or [r["key"] for r in data["refs"]] != ["btc","basket"]):
            raise ValueError("Incomplete rotation report")
        return data
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Phase 41 results unavailable") from exc


@app.get("/api/validation42")
def validation42(response: Response):
    from fastapi import HTTPException
    from .phase42 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Phase 42 results unavailable") from exc


@app.get("/api/regimes43")
def regimes43(response: Response):
    from fastapi import HTTPException
    from .phase43 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Phase 43 results unavailable") from exc


@app.get("/api/audit44")
def audit44(response: Response):
    from fastapi import HTTPException
    from .phase44 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Audit unavailable") from exc


@app.get("/api/phase62")
async def phase62(response: Response):
    response.headers["Cache-Control"] = "no-store"
    worker = getattr(app.state,"phase62",None)
    if worker is None:
        response.status_code = 503
        return None
    return worker.snapshot()


@app.get("/api/phase60")
async def phase60(response: Response):
    response.headers["Cache-Control"] = "no-store"
    worker = getattr(app.state, "phase60", None)
    if worker is None:
        response.status_code = 503
        return None
    return worker.report()


@app.get("/api/phase59")
def phase59(response: Response):
    from fastapi import HTTPException
    from .phase59 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Weekly ML study unavailable") from exc


@app.get("/api/phase58")
def phase58(response: Response):
    from fastapi import HTTPException
    from .phase58 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Reversion study unavailable") from exc


@app.get("/api/phase57")
def phase57(response: Response):
    from fastapi import HTTPException
    from .phase57 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Market regime study unavailable") from exc


@app.get("/api/phase56")
def phase56(response: Response):
    from fastapi import HTTPException
    from .phase56 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Weekly report unavailable") from exc


@app.get("/api/phase55")
def phase55(response: Response):
    from fastapi import HTTPException
    from .phase55 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Pooled report unavailable") from exc


@app.get("/api/phase54")
def phase54(response: Response):
    from fastapi import HTTPException
    from .phase54 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Screening report unavailable") from exc


@app.get("/api/phase53")
def phase53(response: Response):
    from fastapi import HTTPException
    from .phase53 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Re-entry report unavailable") from exc


@app.get("/api/phase52")
def phase52(response: Response):
    from fastapi import HTTPException
    from .phase52 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Stability report unavailable") from exc


@app.get("/api/phase51")
def phase51(response: Response):
    from fastapi import HTTPException
    from .phase51 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Transfer report unavailable") from exc


@app.get("/api/phase50")
def phase50(response: Response):
    from fastapi import HTTPException
    from .phase50 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Dynamic allocation report unavailable") from exc


@app.get("/api/phase49")
def phase49(response: Response):
    from fastapi import HTTPException
    from .phase49 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Allocation report unavailable") from exc


@app.get("/api/phase48")
def phase48(response: Response):
    from fastapi import HTTPException
    from .phase48 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Exit comparison unavailable") from exc


@app.get("/api/phase47")
def phase47(response: Response):
    from fastapi import HTTPException
    from .phase47 import report
    response.headers["Cache-Control"] = "no-store"
    try:
        return report()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Holding comparison unavailable") from exc


@app.get("/api/phase46")
def phase46(response: Response):
    response.headers["Cache-Control"] = "no-store"
    return report46(getattr(app.state,"phase46",None))


@app.get("/api/intel45")
async def intel45(response: Response):
    return await cached("intel",response,60000)


@app.get("/api/status")
async def status(response: Response):
    return await cached("health",response,30000)


@app.get("/api/scalp33")
async def scalp33(response: Response):
    return await cached("scalp",response,60000)


@app.get("/api/forward37")
async def forward37(response: Response):
    response.headers["Cache-Control"] = "no-store"
    if app.state.forward37 is None:
        response.status_code = 503
    return app.state.forward37


@app.get("/api/news34")
async def news34(response: Response):
    import sqlite3
    from fastapi import HTTPException
    try:
        return await cached("news",response,30000)
    except (OSError,sqlite3.Error) as exc:
        raise HTTPException(503,"RSS archive unavailable") from exc


@app.get("/api/swing/diagnostics")
def diagnostics(response: Response):
    from .diagnose31 import run as audit
    from fastapi import HTTPException
    response.headers["Cache-Control"] = "no-store"
    try:
        return audit()
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        logging.exception("Swing audit unavailable")
        raise HTTPException(503, "Swing diagnostics unavailable") from exc


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    uvicorn.run(app,host="127.0.0.1",port=8791,access_log=False,log_config=None)
