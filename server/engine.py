from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from time import time_ns

from .book import Book
from .decisions import SWING_TIMEFRAMES, VERSION, Decisions, swing_signal
from .market_data.types import INTERVALS, QUOTE_TTL_MS, Quote
from .models import ASSETS, MINUTE, Bar, Tick
from .paper.ledger import PaperLedger
from .plan_review import entry_checks, history
from .shadow import apply_model
from .strategies import latest

FRESH_MS = 15_000
CLOCK_SKEW_MS = 10_000


def now_ms() -> int:
    return time_ns() // 1_000_000


@dataclass(frozen=True)
class Intent:
    side: str
    reason: str
    due: int
    expires: int


class Engine:
    def __init__(self, book: Book, *, production: bool = False, ledger_class=PaperLedger):
        self.book = book
        self.settings = book.settings
        self.halted = book.halted
        self.ticks: dict[str, Tick] = {}
        self.feeds = {"Binance": "Connecting", "Alpaca IEX": "Credentials required"}
        self.signals: dict[str, dict] = {}
        self.intents: dict[str, Intent] = {}
        self.last_closed: dict[str, int] = {}
        self.production = production
        self.quotes: dict[str, Quote] = {}
        self.depth = {}
        self.minute_flow = {}
        self.context = None
        self.sessions: dict[str, str] = {}
        self.session_guards = {}
        self.entitlements = {"Binance": "PUBLIC"}
        self.instrument_rules: dict[str, dict] = {}
        self.candles_closed: dict[tuple[str, str], int] = {}
        self.live_candles: dict[tuple[str, str], int] = {}
        self.league_hours = {}
        self.models = None
        self.shadow = None
        self.bot_mode = "PAUSED"
        self.paper = ledger_class(self) if production else None
        self.decisions = Decisions(book) if production else None
        self.swing_seen: dict[tuple[str, str], int] = {}
        self.plan_cache = {}

    def status(self, provider: str, status: str):
        self.feeds[provider] = status
        if status != "Connected":
            for symbol, asset in ASSETS.items():
                if asset.provider == provider:
                    self.ticks.pop(symbol, None)
                    self.quotes.pop(symbol, None)
                    self.depth.pop(symbol, None)
                    self.minute_flow.pop(symbol, None)
                    self.sessions.pop(symbol, None)
                    self.intents.pop(symbol, None)
                    self.signals.pop(symbol, None)
                    self.league_hours.pop(symbol, None)
                    for timeframe in SWING_TIMEFRAMES:
                        self.swing_seen.pop((symbol, timeframe), None)
                        self.live_candles.pop((symbol, timeframe), None)

    def market_session(self, symbol, at):
        guard = self.session_guards.get(ASSETS[symbol].provider)
        if guard:
            scheduled = guard(symbol, at)
            if scheduled != "OPEN":
                return scheduled
        return self.sessions.get(symbol, "UNKNOWN")

    def quote(self, symbol: str, at: int) -> Quote | None:
        quote = self.quotes.get(symbol)
        if quote and quote.current(at) and self.market_session(symbol, at) == "OPEN":
            return quote
        return None

    def liquidity(self, quote, at):
        if not quote or quote.source != "Binance" or self.feeds["Binance"] != "Connected":
            return None
        depth = self.depth.get(quote.symbol)
        venue_time = at + quote.clock_offset_ms
        if (not depth or depth["sequence"] != quote.sequence or not quote.current(at)
                or not -1000 <= venue_time - quote.event_time <= QUOTE_TTL_MS):
            return None
        flow = self.minute_flow.get(quote.symbol)
        if flow and flow["minute"] != venue_time // MINUTE * MINUTE - MINUTE:
            flow = None
        return {**depth, "flow": flow, "valid_until": min(quote.received_at,
                quote.event_time - quote.clock_offset_ms) + QUOTE_TTL_MS}

    def on_quote(self, quote: Quote, at: int | None = None):
        self.quotes[quote.symbol] = quote
        if self.paper:
            at = now_ms() if at is None else at
            self.paper.on_quote(quote, at)
            if self.quote(quote.symbol, at):
                for timeframe in SWING_TIMEFRAMES:
                    closed = self.candles_closed.get((quote.symbol, timeframe))
                    if closed is not None:
                        self.evaluate_swing(quote.symbol, timeframe, closed, at)

    def evaluate_swing(self, symbol, timeframe, closed, at):
        key = symbol, timeframe
        if not self.decisions or self.swing_seen.get(key) == closed:
            return
        source = ASSETS[symbol].provider
        duration = INTERVALS[timeframe]
        bars = self.book.market_bars(source, symbol, timeframe, 250, closed + duration)
        quality = "OK" if self.quote(symbol, at) and bars and bars[-1].time == closed else "STALE"
        action, regime, reasons, features = swing_signal(bars, self.settings.strategy, timeframe, quality)
        ml_score, active_version = None, None
        if self.settings.signal_mode == "hybrid" and quality == "OK" and regime not in {"Warm-up", "Waiting"}:
            active_version = self.shadow.active(symbol, timeframe) if self.shadow else None
            artifact = self.models.get(active_version) if active_version else None
            action, reasons, ml_score, active_version = apply_model(bars, artifact, "hybrid", action, reasons)
        payload = {"symbol": symbol, "asset_class": ASSETS[symbol].category,
                   "timestamp": datetime.fromtimestamp((closed + duration) / 1000, UTC).isoformat(),
                   "recorded_at": at, "time": closed, "timeframe": timeframe,
                   "action": action, "regime": regime, "bars": len(bars), "model_version": active_version or VERSION,
                   "signal_reasons": reasons, "technical_features": features, "indicators": features,
                   "ml_score": ml_score, "news_summary_status": "UNAVAILABLE",
                   "risk_checks": {"passed": False, "reasons": ["Signal only"]}, "data_quality": quality}
        if (timeframe == "1h" and self.live_candles.pop(key, None) == closed and
                self.bot_mode == "RUNNING" and self.settings.auto_trade and action != "HOLD"):
            position = self.paper.position(symbol)
            if (action == "BUY" and not position) or (action == "SELL" and position):
                try:
                    self.paper.submit(symbol, action, "MARKET", None, None,
                                      f"swing:{symbol}:{timeframe}:{closed}", at, self.settings.strategy)
                    payload["risk_checks"] = {"passed": True, "reasons": []}
                except ValueError as exc:
                    payload["risk_checks"] = {"passed": False, "reasons": [str(exc)]}
                    self.paper.risk.event(at, "AUTO_ORDER_REJECTION", str(exc), symbol)
        self.decisions.store(source, payload, self.settings.strategy if self.settings.signal_mode == "technical"
                             else f"{self.settings.strategy}:hybrid")
        self.swing_seen[key] = closed
        if timeframe == "1h":
            payload["entry_checks"] = entry_checks(bars, self.settings.strategy, regime,
                                                   self.settings.signal_mode, ml_score)
            self.signals[symbol] = payload

    def mark(self, symbol: str, at: int) -> Tick | None:
        if self.production:
            quote = self.quote(symbol, at)
            return Tick(symbol, quote.event_time, float(quote.bid)) if quote else None
        tick = self.ticks.get(symbol)
        if tick and -CLOCK_SKEW_MS <= at - tick.time <= FRESH_MS:
            return tick
        return None

    def configure(self, settings):
        if self.paper:
            self.paper.configure(settings)
        else:
            self.book.configure(settings)
        self.settings = settings
        self.intents.clear()
        self.signals.clear()
        self.swing_seen.clear()

    def halt(self, value: bool):
        if value and self.paper:
            self.paper.kill()
        else:
            self.book.set_halt(value)
        self.halted = value
        self.intents.clear()
        if self.paper:
            self.bot_mode = "PAUSED"
            self.paper.risk.event(now_ms(), "BOT_STATE", "Emergency stop" if value else "Emergency stop released",
                                  severity="INFO")

    def set_bot(self, mode: str, at: int):
        if self.halted and mode == "RUNNING":
            raise ValueError("Emergency stop is active.")
        if mode == "RUNNING" and not any(self.quote(symbol, at) for symbol in self.quotes):
            raise ValueError("No fresh real-time quote for this asset.")
        self.bot_mode = mode
        if mode != "RUNNING":
            self.paper.pause_entries("Paper bot is paused or stopped.")
        self.paper.risk.event(at, "BOT_STATE", mode, severity="INFO")
        return {"mode": mode}

    def queue(self, symbol: str, side: str, reason: str, at: int):
        if self.production:
            raise ValueError("Use the quote-based paper order endpoint.")
        if self.halted:
            raise ValueError("Emergency stop is active.")
        if not self.mark(symbol, at):
            raise ValueError("No fresh real-time trade for this asset.")
        position = next((row for row in self.book.positions() if row["symbol"] == symbol), None)
        if (side == "BUY" and position) or (side == "SELL" and not position):
            raise ValueError("Order requires an empty position for BUY or an open position for SELL.")
        if side == "BUY":
            account = next(row for row in self.book.accounts() if row["currency"] == ASSETS[symbol].currency)
            if account["risk_halted"]:
                raise ValueError("New buys are blocked by the account drawdown limit.")
            if self.buy_budget(account, at) <= 0:
                raise ValueError("No buying capacity. Check available cash, live marks, and the exposure limit.")
        pending = self.intents.get(symbol)
        if pending and pending.expires >= at:
            if pending.side == side:
                return
            raise ValueError("A conflicting simulated order is already queued.")
        due = at + self.settings.latency_ms
        self.intents[symbol] = Intent(side, reason, due, due + FRESH_MS)

    def on_bar(self, symbol: str, bar: Bar, at: int):
        self.book.save_bars(symbol, [bar])
        if bar.time <= self.last_closed.get(symbol, 0) or not -CLOCK_SKEW_MS <= at - (bar.time + MINUTE) <= 90_000:
            return
        self.last_closed[symbol] = bar.time
        bars = self.book.bars(symbol, 500, bar.time + MINUTE)
        # Binance has continuous trading. A missing candle invalidates earlier warm-up bars.
        if ASSETS[symbol].provider == "Binance":
            start = 0
            for index in range(1, len(bars)):
                if bars[index].time - bars[index - 1].time != MINUTE:
                    start = index
            bars = bars[start:]
        signal = latest(bars, self.settings.strategy)
        self.signals[symbol] = dict(signal, time=bar.time)
        if self.settings.auto_trade and signal["action"] != "HOLD":
            try:
                self.queue(symbol, signal["action"], self.settings.strategy, at)
            except ValueError:
                pass

    def on_tick(self, tick: Tick, at: int):
        previous = self.ticks.get(tick.symbol)
        if not -CLOCK_SKEW_MS <= at - tick.time <= FRESH_MS or (previous and tick.time < previous.time):
            return
        self.ticks[tick.symbol] = tick
        positions = self.book.positions()
        position = next((row for row in positions if row["symbol"] == tick.symbol), None)
        if position:
            with self.book.db:
                self.book.db.execute("UPDATE positions SET peak=? WHERE symbol=? AND peak<?",
                                     (tick.price, tick.symbol, tick.price))
            reason = self.settings.exit_reason(tick.price, position["entry"], max(position["peak"], tick.price))
            if reason and not self.halted:
                self.queue(tick.symbol, "SELL", reason, at)
        intent = self.intents.get(tick.symbol)
        if not self.halted and intent and at >= intent.due:
            if at > intent.expires:
                self.intents.pop(tick.symbol)
            elif tick.time >= intent.due:
                self.intents.pop(tick.symbol)
                self.execute(tick, intent, at)
        if positions:
            with self.book.db:
                self.update_risk(ASSETS[tick.symbol].currency, at)

    def valuation(self, currency: str, at: int) -> float | None:
        value = 0.0
        for position in self.book.positions():
            symbol = position["symbol"]
            if ASSETS[symbol].currency == currency:
                tick = self.mark(symbol, at)
                if not tick:
                    return None
                value += position["quantity"] * tick.price
        return value

    def update_risk(self, currency: str, at: int):
        exposure = self.valuation(currency, at)
        if exposure is None:
            return
        account = next(row for row in self.book.accounts() if row["currency"] == currency)
        equity = account["cash"] + exposure
        high = max(account["high_water"], equity)
        blocked = account["risk_halted"] or equity <= high * (1 - self.settings.max_drawdown_pct / 100)
        if high != account["high_water"] or blocked != account["risk_halted"]:
            self.book.db.execute("UPDATE accounts SET high_water=?,risk_halted=? WHERE currency=?",
                                 (high, blocked, currency))

    def buy_budget(self, account: dict, at: int) -> float:
        exposure = self.valuation(account["currency"], at)
        if exposure is None:
            return 0.0
        cash = account["cash"]
        equity = cash + exposure
        fee_multiplier = 1 + self.settings.fee_bps / 10_000
        room = equity * self.settings.max_exposure_pct / 100 - exposure
        return min(equity * self.settings.allocation_pct / 100, cash / fee_multiplier, room)

    def execute(self, tick: Tick, intent: Intent, at: int):
        symbol, side = tick.symbol, intent.side
        currency = ASSETS[symbol].currency
        price = self.settings.fill_price(tick.price, side)
        with self.book.transaction():
            self.update_risk(currency, at)
            account = next(row for row in self.book.accounts() if row["currency"] == currency)
            position = next((row for row in self.book.positions() if row["symbol"] == symbol), None)
            pnl = None
            if side == "BUY" and not position and not account["risk_halted"]:
                budget = self.buy_budget(account, at)
                if budget <= 0:
                    return
                quantity = budget / price
                fee = self.settings.fee(budget)
                cash_change = -budget - fee
                self.book.db.execute("INSERT INTO positions VALUES (?,?,?,?,?)",
                                     (symbol, quantity, price, fee, tick.price))
            elif side == "SELL" and position:
                quantity = position["quantity"]
                notional = quantity * price
                fee = self.settings.fee(notional)
                cash_change = notional - fee
                pnl = cash_change - quantity * position["entry"] - position["entry_fee"]
                self.book.db.execute("DELETE FROM positions WHERE symbol=?", (symbol,))
            else:
                return
            friction = abs(price - tick.price) * quantity
            self.book.db.execute("UPDATE accounts SET cash=max(0,cash+?) WHERE currency=?",
                                 (cash_change, currency))
            self.book.db.execute(
                "INSERT INTO fills(symbol,time,side,quantity,price,fee,friction,pnl,reason) VALUES (?,?,?,?,?,?,?,?,?)",
                (symbol, tick.time, side, quantity, price, fee, friction, pnl, intent.reason),
            )
            self.update_risk(currency, at)

    def snapshot(self, at: int) -> dict:
        assets = []
        latest_fill = self.book.db.execute("SELECT MAX(id) FROM paper_fills").fetchone()[0] if self.paper else None
        orders = self.paper.history() if self.paper else []
        active = {row["symbol"]: self.paper.order_json(row) for row in self.paper.open_orders()} if self.paper else {}
        for symbol, asset in ASSETS.items():
            tick = self.mark(symbol, at)
            status = self.feeds.get(asset.provider, "No authorized free real-time feed")
            intent = self.intents.get(symbol)
            pending = active.get(symbol) or (asdict(intent) if intent and at <= intent.expires else None)
            quote = self.quote(symbol, at)
            signal = self.signals.get(symbol)
            evidence = None
            if (self.paper and quote and not self.halted and asset.provider == "Binance" and signal
                    and signal.get("regime") in {"Trending", "Ranging", "High volatility"}
                    and signal.get("model_version") and signal.get("data_quality") == "OK"
                    and signal.get("time") == at // 3600000 * 3600000 - 3600000):
                strategy = self.settings.strategy + (":hybrid" if self.settings.signal_mode == "hybrid" else "")
                key = (latest_fill, strategy, signal["model_version"], signal["regime"])
                if self.plan_cache.get(symbol, (None,))[0] != key:
                    self.plan_cache[symbol] = (key, history(self.book.db, symbol, *key[1:]))
                evidence = self.plan_cache[symbol][1]
            feed_state = ("REALTIME" if quote else "STALE" if status == "Connected" else
                          "DISCONNECTED" if status in {"Connecting", "Recovering", "Disconnected · reconnecting"}
                          else "UNAVAILABLE")
            limits = None
            if self.paper and quote and asset.provider == "Binance":
                try:
                    step, minimum, maximum, price_step, notional = self.paper.rules(symbol, "LIMIT")
                    limits = dict(step=float(step), minimum=float(minimum), maximum=float(maximum),
                                  tick=float(price_step), notional=float(notional))
                except (KeyError, ValueError):
                    pass
            assets.append(dict(asdict(asset), price=tick.price if tick else None, limits=limits,
                               time=tick.time if tick else None,
                               status="Live" if tick else "No recent trades" if status == "Connected" else status,
                               signal=signal if tick else None,
                               plan_evidence=evidence,
                               trade_plan=self.paper.trade_plan(symbol, quote, signal, pending, at)
                               if self.paper else None,
                               pending=pending,
                               quote=asdict(quote) if quote else None, feed_state=feed_state,
                               liquidity=self.liquidity(quote, at),
                               context=self.context.snapshot(symbol, at) if self.context and asset.provider=="Binance" else None,
                               market_session=self.market_session(symbol, at),
                               data_age_ms=at - quote.received_at if quote else None,
                               last_candle=self.candles_closed.get((symbol, "1m")),
                               entitlement=self.entitlements.get(asset.provider, "UNAVAILABLE")))
        if self.paper:
            accounts, positions, fills = self.paper.snapshot(at)
            return {"assets": assets, "research_assets": self.extra.assets(at) if hasattr(self,"extra") else [],
                    "accounts": accounts, "positions": positions, "orders": orders,
                    "fills": fills, "halted": self.halted, "execution_enabled": True,
                    "bot_mode": self.bot_mode, "events": self.paper.risk.events(20),
                    "settings": self.settings.model_dump()}
        accounts = self.book.accounts()
        for account in accounts:
            value = self.valuation(account["currency"], at)
            account["equity"] = account["cash"] + value if value is not None else None
        positions = self.book.positions()
        for position in positions:
            mark = self.mark(position["symbol"], at)
            position["mark"] = mark.price if mark else None
            position["unrealized"] = ((mark.price - position["entry"]) * position["quantity"] -
                                      position["entry_fee"]) if mark else None
        return {"assets": assets, "accounts": accounts, "positions": positions,
                "fills": self.book.fills(), "halted": self.halted, "execution_enabled": not self.production,
                "settings": self.settings.model_dump()}
