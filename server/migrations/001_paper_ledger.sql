CREATE TABLE IF NOT EXISTS paper_schema (version INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS paper_accounts (
    currency TEXT PRIMARY KEY,
    cash INTEGER NOT NULL CHECK (typeof(cash) = 'integer' AND cash >= 0),
    high_water INTEGER NOT NULL CHECK (high_water >= 0),
    risk_halted INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS paper_positions (
    symbol TEXT PRIMARY KEY,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    cost INTEGER NOT NULL CHECK (cost >= 0),
    entry_fee INTEGER NOT NULL CHECK (entry_fee >= 0),
    peak INTEGER NOT NULL CHECK (peak > 0)
);
CREATE TABLE IF NOT EXISTS paper_orders (
    id INTEGER PRIMARY KEY,
    request_key TEXT NOT NULL UNIQUE,
    request_body TEXT NOT NULL,
    symbol TEXT NOT NULL,
    currency TEXT NOT NULL REFERENCES paper_accounts(currency),
    side TEXT NOT NULL CHECK (side IN ('BUY', 'SELL')),
    kind TEXT NOT NULL CHECK (kind IN ('MARKET', 'LIMIT')),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    remaining INTEGER NOT NULL CHECK (remaining BETWEEN 0 AND quantity),
    reserved INTEGER NOT NULL CHECK (reserved >= 0),
    limit_price INTEGER,
    created_at INTEGER NOT NULL,
    eligible_at INTEGER NOT NULL,
    expires_at INTEGER,
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'PARTIAL', 'FILLED', 'CANCELLED', 'REJECTED')),
    reason TEXT NOT NULL,
    terminal_reason TEXT
);
CREATE INDEX IF NOT EXISTS paper_order_queue ON paper_orders(symbol, status, id);
CREATE TABLE IF NOT EXISTS paper_fills (
    id INTEGER PRIMARY KEY,
    order_id INTEGER REFERENCES paper_orders(id),
    symbol TEXT NOT NULL,
    time INTEGER NOT NULL,
    received_at INTEGER,
    quote_id TEXT,
    side TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    price INTEGER NOT NULL,
    fee INTEGER NOT NULL,
    friction INTEGER NOT NULL,
    pnl INTEGER,
    reason TEXT NOT NULL,
    UNIQUE(order_id, quote_id)
);
