# Paper Desk architecture

One FastAPI process binds to loopback and serves the local React build and a same-origin API. The browser renders state and charts and sends user controls. The process owns the database and continues to consume market data when a tab closes.

## Data flow

1. `server/market_data/` normalizes authorized public Binance and optional IEX market data. It tracks source, exchange and receive timestamps, connection state, instrument rules and market status. Closed provider candles are stored in SQLite. A reconnect invalidates live quotes and recovers gaps before trading resumes.
2. `server/engine.py` validates quote freshness and market status. `server/decisions.py` records causal decisions on closed candles. `server/paper/` checks risk, reserves funds, simulates latency and bid/ask fills, and records fills and equity in SQLite. The ledger uses integer units at eight decimal places. USD and USDT are tracked separately.
3. `server/stream.py` serves a shared, throttled server-sent event snapshot. `web/src/` shows feed timestamps, controls, portfolio history and research. Browser storage holds the display language and watchlist.

## Research and persistence

`server/walkforward.py` evaluates chronological technical baselines from persisted candles or user-supplied research CSV. `server/model_research.py` fits and calibrates a local CPU model outside the live event loop. `server/shadow.py` compares versioned artifacts on later closed candles and persists promotion and rollback evidence. CSV and modeled prices reach only research.

`server/book.py` opens SQLite. The paper ledger applies the schema in `server/migrations/` and imports the legacy ledger once. An OS lock prevents two live instances from owning the same database. Startup cancels outstanding orders and pauses the bot. A background task expires outstanding orders even when the feed is disconnected. Emergency state and ledger history survive restarts.

## Local boundaries

The server checks the host and request origin. It serves its own assets, exposes the JSON API schema locally and reports feed and worker state in `/api/health`. Its external runtime connections use read-only market-data endpoints. Optional IEX uses exact `data` OAuth scope. Keep credentials, SQLite files and downloaded market data local. See [provider requirements](PROVIDERS.md) and [verification results](ROADMAP.md).
