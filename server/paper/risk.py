from datetime import UTC, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from ..models import ASSETS


class RiskEngine:
    def __init__(self, ledger):
        self.ledger = ledger
        self.engine = ledger.engine
        self.db = ledger.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS paper_daily_risk (
            currency TEXT PRIMARY KEY, day TEXT NOT NULL, baseline INTEGER NOT NULL, last_equity INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS system_events (
            id INTEGER PRIMARY KEY, time INTEGER NOT NULL, severity TEXT NOT NULL,
            event_type TEXT NOT NULL, message TEXT NOT NULL, symbol TEXT
        );
        CREATE TABLE IF NOT EXISTS paper_equity_points (
            currency TEXT NOT NULL, time INTEGER NOT NULL, equity INTEGER NOT NULL,
            high_water INTEGER NOT NULL, PRIMARY KEY (currency,time)
        );
        """)

    def event(self, at, category, message, symbol=None, *, severity="WARNING"):
        with self.db:
            self.db.execute("INSERT INTO system_events(time,severity,event_type,message,symbol) VALUES (?,?,?,?,?)",
                            (at, severity, category, message, symbol))

    def events(self, limit):
        return [dict(row) for row in self.db.execute("SELECT * FROM system_events ORDER BY id DESC LIMIT ?", (limit,))]

    def observe(self, currency, exposure, at, *, record=True):
        from .ledger import amount, units

        account = self.ledger.account(currency)
        equity = units(amount(account["cash"]) + exposure)
        timezone = UTC if currency == "USDT" else ZoneInfo("America/New_York")
        day = datetime.fromtimestamp(at / 1000, timezone).date().isoformat()
        daily = self.db.execute("SELECT * FROM paper_daily_risk WHERE currency=?", (currency,)).fetchone()
        baseline = equity if not daily else daily["baseline"] if daily["day"] == day else daily["last_equity"]
        if record and (not daily or daily["day"] != day or daily["last_equity"] != equity):
            self.db.execute(
                "INSERT INTO paper_daily_risk VALUES (?,?,?,?) ON CONFLICT(currency) DO UPDATE SET "
                "day=excluded.day,baseline=excluded.baseline,last_equity=excluded.last_equity",
                (currency, day, baseline, equity),
            )
        peak = max(account["high_water"], equity)
        settings = self.engine.settings
        drawdown = bool(account["risk_halted"]) or peak > 0 and (
            Decimal(100) * (peak - equity) >= Decimal(str(settings.max_drawdown_pct)) * peak
        )
        if record and (peak, int(drawdown)) != (account["high_water"], account["risk_halted"]):
            self.db.execute("UPDATE paper_accounts SET high_water=?,risk_halted=? WHERE currency=?",
                            (peak, int(drawdown), currency))
        if record:
            self.db.execute("INSERT INTO paper_equity_points VALUES (?,?,?,?) ON CONFLICT(currency,time) DO UPDATE SET "
                            "equity=excluded.equity,high_water=excluded.high_water "
                            "WHERE equity<>excluded.equity OR high_water<>excluded.high_water",
                            (currency, at // 60_000 * 60_000, equity, peak))
        if drawdown:
            return "Account drawdown limit reached."
        if baseline and Decimal(100) * (baseline - equity) >= Decimal(str(settings.daily_loss_pct)) * baseline:
            return "Daily loss limit reached."
        return None

    def entry(self, symbol, quote, exposure, at, *, preview=False):
        if not preview and self.engine.bot_mode != "RUNNING":
            return "Paper bot is paused or stopped."
        if not self.engine.quote(symbol, at) or exposure is None:
            return "No fresh real-time quote for this asset."
        currency = ASSETS[symbol].currency
        blocked = self.observe(currency, exposure, at, record=not preview)
        if blocked:
            return blocked
        if not self.ledger.position(symbol):
            held = sum(ASSETS[row["symbol"]].currency == currency for row in self.ledger.positions())
            if held >= self.engine.settings.max_positions:
                return "Maximum open positions reached."
        return None

    def trade_budget(self, equity, entry, quote):
        settings = self.engine.settings
        stop = entry * Decimal(str(settings.stop_loss_pct)) / 100
        fees = entry * Decimal(str(settings.fee_bps)) * 2 / 10_000
        exit_slippage = entry * Decimal(str(settings.slippage_bps)) / 10_000
        cost = stop + fees + exit_slippage + (quote.ask - quote.bid)
        if cost <= 0:
            raise ValueError("Invalid stop distance.")
        return equity * Decimal(str(settings.risk_per_trade_pct)) / 100 / cost * entry
