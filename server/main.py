import asyncio
import os
from contextlib import asynccontextmanager
from dataclasses import asdict
from functools import partial
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .alpaca import ALPACA, alpaca_history, alpaca_session
from .book import Book
from .engine import Engine, now_ms
from .feeds import BINANCE, binance_history, binance_session, reconnect
from .models import ASSETS, Settings
from .research import compare, parse_csv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


class Order(BaseModel):
    symbol: str
    side: Literal["BUY", "SELL"]


class Halt(BaseModel):
    halted: bool


class Backtest(BaseModel):
    symbol: str
    test_pct: int = Field(30, ge=20, le=45)
    csv: str | None = Field(None, max_length=2_000_000)


def create_app(path: Path = ROOT / "data" / "paper.sqlite3", *, live: bool = True) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        book = Book(path)
        engine = Engine(book)
        app.state.engine = engine
        workers = []
        if live:
            workers.append(asyncio.create_task(reconnect(
                engine, BINANCE, partial(binance_session, engine), partial(binance_history, engine)
            )))
            key, secret = os.getenv("ALPACA_KEY_ID", "").strip(), os.getenv("ALPACA_SECRET_KEY", "").strip()
            if key and secret:
                engine.status(ALPACA, "Connecting")
                workers.append(asyncio.create_task(reconnect(
                    engine, ALPACA, partial(alpaca_session, engine, key=key, secret=secret),
                    partial(alpaca_history, engine, key, secret)
                )))
        try:
            yield
        finally:
            for worker in workers:
                worker.cancel()
            await asyncio.gather(*workers, return_exceptions=True)
            book.db.close()

    app = FastAPI(title="Paper Trading Desk", lifespan=lifespan)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    @app.middleware("http")
    async def local_mutations(request: Request, call_next):
        origin = request.headers.get("origin")
        expected = f"{request.url.scheme}://{request.headers.get('host')}"
        if request.method not in {"GET", "HEAD", "OPTIONS"} and origin is not None and origin != expected:
            return JSONResponse({"detail": "Use the local trading desk origin."}, status_code=403)
        return await call_next(request)

    @app.get("/api/state")
    async def state():
        return app.state.engine.snapshot(now_ms())

    @app.get("/api/bars")
    async def bars(symbol: str, limit: int = Query(300, ge=1, le=1000)):
        if symbol not in ASSETS:
            raise HTTPException(404, "Unknown asset.")
        return [asdict(bar) for bar in app.state.engine.book.bars(symbol, limit)]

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
        return control

    @app.post("/api/orders", status_code=202)
    async def order(request: Order):
        if request.symbol not in ASSETS:
            raise HTTPException(404, "Unknown asset.")
        try:
            app.state.engine.queue(request.symbol, request.side, "Manual paper order", now_ms())
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return {"status": "queued"}

    @app.post("/api/backtest")
    async def backtest(request: Backtest):
        asset = ASSETS.get(request.symbol)
        if not asset or not asset.provider:
            raise HTTPException(404, "Asset has no supported market data source.")
        engine = app.state.engine
        try:
            historical = (await asyncio.to_thread(parse_csv, request.csv, now_ms()) if request.csv is not None
                          else engine.book.bars(request.symbol, 20_000))
            return await asyncio.to_thread(compare, historical, engine.settings, asset.currency, request.test_pct)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    if (ROOT / "web" / "dist").is_dir():
        app.mount("/", StaticFiles(directory=ROOT / "web" / "dist", html=True), name="web")
    return app


app = create_app(Path(os.getenv("PAPER_DB", str(ROOT / "data" / "paper.sqlite3"))))
