import asyncio
import json
import os
import sqlite3
from contextlib import ExitStack, asynccontextmanager, closing, nullcontext
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path
from typing import Literal

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .book import Book
from .engine import Engine, now_ms
from .fed_feed import FedFeed
from .macro import Macro
from .observations import Observations
from .accuracy import report as accuracy_report
from .market_context import MarketContext, compare_flow
from .league import League
from .allocation_forward import AllocationForward
from .forward_review import monitor as monitor_reviews
from .gap_recovery import monitor as monitor_recovery
from .entry_audit import OUTPUT as ENTRY_REPORT
from .regime_audit import OUTPUT as REGIME_REPORT
from .timeframe_audit import OUTPUT as TIMEFRAME_REPORT
from .allocation_audit import OUTPUT as ALLOCATION_REPORT
from .sideways_audit import OUTPUT as SIDEWAYS_REPORT
from .resilience_audit import OUTPUT as RESILIENCE_REPORT
from .loss_audit import OUTPUT as LOSS_REPORT, live_report
from .validation_report import latest as latest_validation
from .market_data.binance import run_binance
from .market_data.iex import ALPACA, oauth_token, run_iex
from .market_data.iex_calendar import equities_session
from .market_data.types import INTERVALS
from .models import ASSETS, Settings
from .model_research import Models, train
from .research import compare, parse_csv
from .runtime import execution_lock, maintain_orders
from .stream import desk_events
from .strategy_forward import ROOT as STUDY_DIR, report as study_report
from .shadow import ShadowRegistry, compare_models
from .walkforward import save_run, walk_forward

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


class Order(BaseModel):
    symbol: str
    side: Literal["BUY", "SELL"]


class JournalEntry(BaseModel):
    symbol: str
    note: str = Field(min_length=1, max_length=2000)


class PaperOrder(Order):
    kind: Literal["MARKET", "LIMIT"] = "MARKET"
    quantity: Decimal | None = Field(None, gt=0, le=1e9, decimal_places=8)
    limit_price: Decimal | None = Field(None, gt=0, le=1e9, decimal_places=8)
    request_key: str = Field(min_length=16, max_length=100)


class Halt(BaseModel):
    halted: bool


class Backtest(BaseModel):
    symbol: str
    test_pct: int = Field(30, ge=20, le=45)
    csv: str | None = Field(None, max_length=2_000_000)


class WalkForward(Backtest):
    timeframe: Literal["1h", "4h", "1d"] = "1h"
    start_time: int | None = Field(None, gt=0)
    end_time: int | None = Field(None, gt=0)


class ModelTraining(BaseModel):
    symbol: str
    timeframe: Literal["1h", "4h", "1d"] = "1h"


class ModelConfirmation(BaseModel):
    version: str = Field(min_length=20, max_length=20)
    confirm: Literal[True]


class ShadowEvaluation(BaseModel):
    version: str = Field(min_length=20, max_length=20)


class ModelRollback(ModelConfirmation, ModelTraining):
    pass


def create_app(path: Path = ROOT / "data" / "paper.sqlite3", *, live: bool = True,
               study_dir: Path = STUDY_DIR) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        with execution_lock(path) if live else nullcontext(), ExitStack() as books:
            book = Book(path)
            workers = []
            try:
                engine = Engine(book, production=live)
                app.state.engine = engine
                app.state.macro = Macro(book.db)
                app.state.research_lock = asyncio.Lock()
                app.state.models = Models(book)
                app.state.shadow = ShadowRegistry(book, app.state.models)
                engine.models, engine.shadow = app.state.models, app.state.shadow
                engine.session_guards[ALPACA] = equities_session
                if live:
                    if path.resolve() == (ROOT/"data"/"phase15.sqlite3").resolve():
                        from .live100 import Monitor, ROOT as lab
                        engine.minute_history_limit = 1000  # 60 complete 15m candles plus current partial bar
                        lab.mkdir(parents=True,exist_ok=True)
                        db = books.enter_context(closing(sqlite3.connect(lab/"forward.sqlite3")))
                        db.execute("PRAGMA journal_mode=WAL")
                        app.state.lab100 = Monitor(engine,db)
                        workers.append(asyncio.create_task(app.state.lab100.run(),name="plans100"))
                        from .live101 import start
                        app.state.lab101 = start(engine,books,workers)
                        from .live102 import start as start102
                        app.state.lab102 = start102(engine,books,workers)
                        from .live104 import start as start104
                        originals=[app.state.lab100,app.state.lab101,*app.state.lab102]
                        app.state.lab104=start104(originals,books,workers)
                        from .live105 import start as start105
                        app.state.lab105=start105(originals,books,workers)
                        for watcher in originals:
                            watcher.engine.daily_buy={}
                    app.state.league = League(engine, books, now_ms())
                    app.state.allocation_forward = AllocationForward(engine, books)
                    workers.append(asyncio.create_task(app.state.allocation_forward.run(), name="allocation-forward"))
                    workers.append(asyncio.create_task(monitor_reviews(path), name="forward-reviews"))
                    workers.append(asyncio.create_task(monitor_recovery(path), name="gap-recovery"))
                    workers.append(asyncio.create_task(app.state.league.run(), name="strategy-league"))
                    engine.context = MarketContext(app.state.macro, fed)
                    workers.append(asyncio.create_task(engine.context.run(), name="market-context"))
                    observations = Observations(engine)
                    workers.append(asyncio.create_task(observations.run(), name="setup-observations"))
                    workers.extend([asyncio.create_task(run_binance(engine), name="binance"),
                                    asyncio.create_task(maintain_orders(engine, now_ms), name="paper-maintenance")])
                    token = oauth_token(os.environ)
                    if token:
                        workers.append(asyncio.create_task(run_iex(engine, token), name="iex"))
                app.state.workers = workers
                yield
            finally:
                for worker in workers:
                    worker.cancel()
                await asyncio.gather(*workers, return_exceptions=True)
                book.db.close()

    app = FastAPI(title="Paper Trading Desk", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    @app.middleware("http")
    async def local_mutations(request: Request, call_next):
        origin = request.headers.get("origin")
        expected = f"{request.url.scheme}://{request.headers.get('host')}"
        cross_site = request.headers.get("sec-fetch-site") == "cross-site"
        if request.url.path.startswith("/api/") and (cross_site or
                request.method not in {"GET", "HEAD", "OPTIONS"} and origin is not None and origin != expected):
            return JSONResponse({"detail": "Use the local trading desk origin."}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "frame-ancestors 'none'; object-src 'none'; base-uri 'self'"
        )
        return response

    @app.get("/api/plans102")
    async def plans102():
        from .live102 import report
        if not getattr(app.state,"lab102",None):
            raise HTTPException(503,"Phase 102 not running")
        result = await asyncio.to_thread(report)
        at = now_ms()
        observers = [app.state.lab101,*app.state.lab102]
        from .live103 import history,snapshot
        result["phase103"]=snapshot([app.state.lab100,*observers],at)
        result["phase103"]["history"]=await asyncio.to_thread(history)
        from .live104 import report as report104
        result["phase104"]=await asyncio.to_thread(report104)
        result["phase104"]["running"]=all(not w.failed and not w.engine.halted and
                                          0<=now_ms()-w.at<5000 for w in app.state.lab104)
        from .live105 import report as report105
        result["phase105"]=await asyncio.to_thread(report105)
        from .phase106 import report as report106
        result["phase106"]=await asyncio.to_thread(report106)
        result["phase105"]["running"]=all(not w.failed and not w.engine.halted and
                                          0<=now_ms()-w.at<5000 for w in app.state.lab105)
        result.update(at=min(w.at for w in observers),active=sum(len(w.active) for w in observers),
                      observing=all(not w.failed and not w.engine.halted and 0<=at-w.at<5000 for w in observers),
                      fresh=[s for w in observers for s in w.symbols if w.engine.quote(s,at)])
        return JSONResponse(result,headers={"Cache-Control":"no-store"})

    @app.get("/api/plans101")
    async def plans101():
        from .live101 import report
        worker = getattr(app.state,"lab101",None)
        if worker is None:
            raise HTTPException(503,"Phase 101 not running")
        result = await asyncio.to_thread(report)
        at = now_ms()
        result.update(at=worker.at,active=len(worker.active),
                      observing=not worker.failed and not worker.engine.halted and 0<=at-worker.at<5000,
                      fresh=[s for s in worker.symbols if worker.engine.quote(s,at)])
        return JSONResponse(result,headers={"Cache-Control":"no-store"})

    @app.get("/api/plans100")
    async def plans100():
        from .live100 import summary, ROOT as lab
        worker = getattr(app.state,"lab100",None)
        if worker is None:
            raise HTTPException(503,"Phase 100 requires the dedicated local Phase 15 service")
        result = await asyncio.to_thread(summary,lab/"forward.sqlite3")
        result.update(at=worker.at, active=len(worker.active),
                      observing=not worker.failed and not worker.engine.halted and
                      0<=now_ms()-worker.at<5000,
                      fresh=[s for s,t in worker.last.items() if 0<=now_ms()-t<5000])
        return JSONResponse(result,headers={"Cache-Control":"no-store"})

    @app.get("/api/evidence99")
    async def evidence99(symbol: Literal["BTCUSDT", "ETHUSDT", "SOLUSDT"]):
        from .evidence99 import snapshot
        result = await snapshot(app.state.engine.book, symbol, now_ms)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})

    @app.get("/api/desk-plan")
    async def desk_plan():
        # Fixed read-only destination. Never forward credentials, pause controls or redirects.
        try:
            async with httpx.AsyncClient(trust_env=False, timeout=2) as client:
                response = await client.get("http://127.0.0.1:8798/api/planner")
                response.raise_for_status()
                data = response.json()
            snapshot = {key: data[key] for key in ("at", "paused", "symbols", "queue", "scans")}
            snapshot["scans"] = {
                symbol: {k: v for k, v in scan.items() if k != "bars"}
                for symbol, scan in data["scans"].items()
            }
            return JSONResponse(snapshot, headers={"Cache-Control": "no-store"})
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
            raise HTTPException(503, "Local planner unavailable") from None

    @app.get("/api/health")
    async def health():
        engine = app.state.engine
        workers = {task.get_name(): "stopped" if task.done() else "running" for task in app.state.workers}
        return {"status": "ok" if "stopped" not in workers.values() else "degraded", "paper_only": True,
                "bot_mode": "HALTED" if engine.halted else engine.bot_mode,
                "feeds": engine.feeds, "workers": workers}

    @app.get("/api/resilience-audit")
    def resilience_audit():
        try:
            return json.loads(RESILIENCE_REPORT.read_text(encoding="utf8")) if RESILIENCE_REPORT.is_file() else None
        except (OSError, ValueError):
            raise HTTPException(503, "Unavailable") from None

    @app.get("/api/sideways-audit")
    def sideways_audit():
        try:
            return json.loads(SIDEWAYS_REPORT.read_text(encoding="utf8")) if SIDEWAYS_REPORT.is_file() else None
        except (OSError, ValueError):
            raise HTTPException(503, "Unavailable") from None

    @app.get("/api/allocation-audit")
    def allocation_audit():
        try:
            return json.loads(ALLOCATION_REPORT.read_text(encoding="utf8")) if ALLOCATION_REPORT.is_file() else None
        except (OSError, ValueError):
            raise HTTPException(503, "Unavailable") from None

    @app.get("/api/timeframe-audit")
    def timeframe_audit():
        try:
            return json.loads(TIMEFRAME_REPORT.read_text(encoding="utf8")) if TIMEFRAME_REPORT.is_file() else None
        except (OSError, ValueError):
            raise HTTPException(503, "Unavailable") from None

    @app.get("/api/regime-audit")
    def regime_audit():
        try:
            return json.loads(REGIME_REPORT.read_text(encoding="utf8")) if REGIME_REPORT.is_file() else None
        except (OSError, ValueError):
            raise HTTPException(503, "Unavailable") from None

    @app.get("/api/entry-audit")
    def entry_audit():
        try:
            return json.loads(ENTRY_REPORT.read_text(encoding="utf8")) if ENTRY_REPORT.is_file() else None
        except (OSError, ValueError):
            raise HTTPException(503, "Unavailable") from None

    @app.get("/api/loss-audit")
    def loss_audit(role: Literal["history","A","B","C","D","E","F","G","H"]="history"):
        try:
            if role == "history":
                if not LOSS_REPORT.is_file():
                    return None
                return json.loads(LOSS_REPORT.read_text(encoding="utf8"))
            if not live:
                raise HTTPException(503, "Unavailable")
            return live_report(path.parent / (path.name+".league") / f"{role}.sqlite3")
        except (OSError, sqlite3.Error, ValueError, ArithmeticError):
            raise HTTPException(503, "Unavailable") from None

    @app.get("/api/forward-review")
    def forward_review():
        if not live:
            raise HTTPException(503, "Unavailable")
        try:
            return json.loads(path.with_suffix(".review.json").read_text(encoding="utf8"))
        except (OSError,ValueError):
            return None

    @app.get("/api/gap-recovery")
    def gap_recovery():
        if not live:
            raise HTTPException(503, "Unavailable")
        try:
            return json.loads(path.with_suffix(".recovery.json").read_text(encoding="utf8"))
        except (OSError,ValueError):
            return None

    @app.get("/api/allocation-forward")
    async def allocation_forward():
        if not live:
            raise HTTPException(503, "Unavailable")
        return app.state.allocation_forward.report(now_ms())

    @app.get("/api/league")
    async def league():
        if not live:
            raise HTTPException(503, "Unavailable")
        return app.state.league.report(now_ms())

    @app.get("/api/observations")
    async def observations():
        if not live:
            return []
        db = app.state.engine.book.db
        rows = db.execute("SELECT o.*,e.aligned,e.confirmed,f.score,g.detail,l.imbalance,l.delta FROM setup_observations o "
                          "LEFT JOIN setup_liquidity l ON l.id=o.id "
                          "LEFT JOIN setup_forecasts f ON f.id=o.id LEFT JOIN setup_gaps g ON g.id=o.id "
                          "LEFT JOIN setup_evidence e ON e.id=o.id ORDER BY o.id DESC LIMIT 2000").fetchall()
        return [dict(row) for row in rows]

    @app.get("/api/pooled-validation")
    def pooled_validation():
        try:
            return latest_validation()
        except (ValueError, OSError, KeyError, TypeError, IndexError, ArithmeticError):
            raise HTTPException(503, "Unavailable") from None

    @app.get("/api/accuracy")
    def accuracy(symbol: Literal["All", "BTCUSDT", "ETHUSDT", "SOLUSDT"] = "All",
                 frame: Literal["All", "15m", "1h"] = "All", side: Literal["All", "BUY", "SELL"] = "All"):
        if not live:
            raise HTTPException(503, "Unavailable")
        return {**accuracy_report(path, symbol, frame, side),
                "flow":compare_flow(path, symbol, frame, side)}

    @app.get("/api/strategy-forward")
    def forward_status():
        if not (study_dir / "market.sqlite3").is_file():
            return {"status": "not_started"}
        try:
            return {"status": "ready", **study_report(study_dir, now_ms())}
        except (sqlite3.Error, OSError, TypeError, KeyError, ValueError) as exc:
            raise HTTPException(503, "Shadow study unavailable") from exc

    fed = FedFeed()

    @app.get("/api/macro/{source}")
    async def macro(source: Literal["bls", "fed"]):
        return await app.state.macro.read(source) if live else None

    @app.get("/api/fed-news")
    async def fed_news():
        return await fed.get() if live else []

    @app.get("/api/journal")
    async def journal():
        return [dict(row) for row in app.state.engine.book.db.execute(
            "SELECT id,time,symbol,note FROM desk_journal ORDER BY id DESC LIMIT 200")]

    @app.post("/api/journal", status_code=201)
    async def add_note(entry: JournalEntry):
        extra = getattr(app.state.engine,"extra",None)
        if (entry.symbol not in ASSETS and (not extra or entry.symbol not in extra.binance_symbols)) or not entry.note.strip():
            raise HTTPException(422, "Invalid journal entry")
        book = app.state.engine.book
        with book.transaction():
            cursor = book.db.execute("INSERT INTO desk_journal(time,symbol,note) VALUES (?,?,?)",
                                     (now_ms(), entry.symbol, entry.note.strip()))
        return {"id": cursor.lastrowid}

    @app.get("/api/state")
    async def state():
        return app.state.engine.snapshot(now_ms())

    @app.get("/api/stream")
    async def stream(request: Request):
        return StreamingResponse(desk_events(app.state.engine, request.is_disconnected),
                                 media_type="text/event-stream", headers={"Cache-Control": "no-cache"})

    @app.get("/api/signals")
    async def signals(limit: int = Query(50, ge=1, le=1000)):
        decisions = app.state.engine.decisions
        return decisions.recent(limit) if decisions else []

    @app.get("/api/bars")
    async def bars(symbol: str, limit: int = Query(300, ge=1, le=1000),
                   timeframe: Literal["1m", "1h", "4h", "1d"] = "1m"):
        extra = getattr(app.state.engine,"extra",None)
        if extra and symbol in extra.binance_symbols:
            return [asdict(b) for b in extra.market_bars("Binance",symbol,timeframe,limit)]
        if symbol not in ASSETS:
            raise HTTPException(404, "Unknown asset.")
        book = app.state.engine.book
        asset = ASSETS[symbol]
        records = book.market_bars(asset.provider, symbol, timeframe, limit)
        if timeframe == "1m" and not records:
            records = book.bars(symbol, limit)
        return [asdict(bar) for bar in records]

    @app.put("/api/settings")
    async def settings(config: Settings):
        try:
            app.state.engine.configure(config)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return config

    @app.post("/api/halt")
    async def halt(control: Halt):
        app.state.engine.halt(control.halted)
        if live and control.halted:
            app.state.engine.league_hours.clear()
            app.state.league.step(now_ms())
            app.state.allocation_forward.step(now_ms())
        return control

    @app.post("/api/paper/bot/{action}")
    async def bot(action: Literal["start", "resume", "pause", "stop"]):
        engine = app.state.engine
        if not engine.paper:
            raise HTTPException(409, "Paper execution is paused.")
        modes = {"start": "RUNNING", "resume": "RUNNING", "pause": "PAUSED", "stop": "STOPPED"}
        try:
            return engine.set_bot(modes[action], now_ms())
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.get("/api/system/events")
    async def system_events(limit: int = Query(50, ge=1, le=500)):
        paper = app.state.engine.paper
        return paper.risk.events(limit) if paper else []

    @app.post("/api/orders", status_code=202)
    async def order(request: Order):
        if request.symbol not in ASSETS:
            raise HTTPException(404, "Unknown asset.")
        try:
            app.state.engine.queue(request.symbol, request.side, "Manual paper order", now_ms())
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return {"status": "queued"}

    @app.get("/api/paper/orders")
    async def paper_orders():
        paper = app.state.engine.paper
        return paper.history() if paper else []

    @app.get("/api/paper/equity")
    async def paper_equity(currency: Literal["USDT", "USD"], limit: int = Query(480, ge=1, le=1440)):
        paper = app.state.engine.paper
        return paper.equity_history(currency, limit) if paper else []

    @app.post("/api/paper/orders", status_code=202)
    async def create_paper_order(request: PaperOrder):
        if request.symbol not in ASSETS:
            raise HTTPException(404, "Unknown asset.")
        paper = app.state.engine.paper
        if not paper:
            raise HTTPException(409, "Paper execution is paused.")
        try:
            return paper.submit(request.symbol, request.side, request.kind, request.quantity, request.limit_price,
                                request.request_key, now_ms(), "Manual paper order")
        except ValueError as exc:
            paper.risk.event(now_ms(), "MANUAL_ORDER_REJECTION", str(exc), request.symbol)
            raise HTTPException(409, str(exc)) from exc

    @app.post("/api/paper/orders/{order_id}/cancel")
    async def cancel_paper_order(order_id: int):
        paper = app.state.engine.paper
        if not paper:
            raise HTTPException(409, "Paper execution is paused.")
        try:
            return paper.cancel(order_id)
        except KeyError as exc:
            raise HTTPException(404, "Unknown paper order.") from exc

    @app.post("/api/backtest")
    async def backtest(request: Backtest):
        asset = ASSETS.get(request.symbol)
        if not asset or not asset.provider:
            raise HTTPException(404, "Asset has no supported market data source.")
        engine = app.state.engine
        try:
            historical = (await asyncio.to_thread(parse_csv, request.csv, now_ms()) if request.csv is not None
                          else engine.book.market_bars(asset.provider, request.symbol, "1m", 20_000)
                          or engine.book.bars(request.symbol, 20_000))
            return await asyncio.to_thread(compare, historical, engine.settings, asset.currency, request.test_pct)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/api/backtests", status_code=201)
    async def walk_forward_run(request: WalkForward):
        engine = app.state.engine
        asset = ASSETS.get(request.symbol)
        if not asset or not asset.provider:
            raise HTTPException(404, "Asset has no supported market data source.")
        if request.start_time and request.end_time and request.start_time >= request.end_time:
            raise HTTPException(422, "Start date must precede end date.")
        lock = app.state.research_lock
        if lock.locked():
            raise HTTPException(409, "Another backtest is running. Try again after it finishes.")
        async with lock:
            settings = engine.settings
            at = now_ms()
            step = INTERVALS[request.timeframe]
            try:
                historical = (await asyncio.to_thread(parse_csv, request.csv, at, request.timeframe)
                              if request.csv is not None else engine.book.market_bars(
                                  asset.provider, asset.symbol, request.timeframe, 5_000,
                                  before=min(request.end_time or at, at) - step + 1,
                              ))
                report = await asyncio.to_thread(walk_forward, historical, settings, asset.currency,
                                                 request.timeframe, request.test_pct, start_time=request.start_time,
                                                 end_time=request.end_time)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            config = request.model_dump(exclude={"csv"}) | {
                "settings": settings.model_dump(), "input": "csv" if request.csv is not None else asset.provider,
            }
            return {"id": save_run(engine.book, asset.symbol, at, config, report),
                    "symbol": asset.symbol, "configuration": config, **report}

    @app.get("/api/backtests/{run_id}")
    async def saved_backtest(run_id: int):
        book = app.state.engine.book
        if not book.db.execute("SELECT 1 FROM sqlite_master WHERE name='backtest_runs'").fetchone():
            raise HTTPException(404, "Backtest run not found.")
        row = book.db.execute("SELECT * FROM backtest_runs WHERE id=?", (run_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Backtest run not found.")
        return {"id": row["id"], "symbol": row["symbol"], "configuration": json.loads(row["configuration"]),
                **json.loads(row["report"])}

    @app.get("/api/models")
    async def models():
        return app.state.models.list()

    @app.get("/api/model-governance")
    async def model_governance():
        return app.state.shadow.overview()

    @app.post("/api/model-governance/shadow", status_code=201)
    async def shadow_run(request: ShadowEvaluation):
        challenger = app.state.models.get(request.version)
        if challenger is None:
            raise HTTPException(404, "Model version not found.")
        engine = app.state.engine
        config = challenger["config"]
        asset, timeframe = ASSETS[config["symbol"]], config["timeframe"]
        current = app.state.shadow.active(asset.symbol, timeframe)
        if current == request.version:
            raise HTTPException(409, "Choose a challenger other than the active model.")
        champion = app.state.models.get(current) if current else None
        lock = app.state.research_lock
        if lock.locked():
            raise HTTPException(409, "Another research job is running.")
        async with lock:
            now = now_ms()
            bars = engine.book.market_bars(asset.provider, asset.symbol, timeframe, 5_000,
                                            before=now - INTERVALS[timeframe] + 1)
            try:
                report = await asyncio.to_thread(compare_models, bars, engine.settings, champion, challenger)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            return app.state.shadow.record(report, now)

    @app.get("/api/model-governance/shadow/{id}")
    async def saved_shadow(id: int):
        report = app.state.shadow.read(id)
        if report is None:
            raise HTTPException(404, "Shadow comparison not found.")
        return report

    @app.post("/api/model-governance/shadow/{id}/promote")
    async def promote_model(id: int, request: ModelConfirmation):
        try:
            return app.state.shadow.promote(id, request.version, now_ms())
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post("/api/model-governance/rollback")
    async def rollback_model(request: ModelRollback):
        try:
            return app.state.shadow.rollback(request.symbol, request.timeframe, request.version, now_ms())
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.get("/api/models/{version}")
    async def model(version: str):
        artifact = app.state.models.get(version)
        if artifact is None:
            raise HTTPException(404, "Model version not found.")
        return artifact

    @app.post("/api/models/train", status_code=201)
    async def train_model(request: ModelTraining):
        asset = ASSETS.get(request.symbol)
        if not asset or asset.currency != "USDT":
            raise HTTPException(422, "Local ML currently requires crypto candles.")
        lock = app.state.research_lock
        if lock.locked():
            raise HTTPException(409, "Another research job is running.")
        async with lock:
            engine = app.state.engine
            at = now_ms()
            bars = engine.book.market_bars(asset.provider, asset.symbol, request.timeframe, 5_000,
                                            before=at - INTERVALS[request.timeframe] + 1)
            try:
                artifact = await asyncio.to_thread(train, bars, engine.settings, asset.symbol, asset.currency, request.timeframe)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            app.state.models.store(artifact, at)
            return artifact

    if (ROOT / "web" / "dist").is_dir():
        app.mount("/", StaticFiles(directory=ROOT / "web" / "dist", html=True), name="web")
    return app


app = create_app(Path(os.getenv("PAPER_DB", str(ROOT / "data" / "paper.sqlite3"))))
