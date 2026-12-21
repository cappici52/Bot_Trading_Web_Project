import json
import sqlite3
from decimal import ROUND_CEILING, ROUND_DOWN, ROUND_HALF_EVEN, Decimal
from pathlib import Path

from ..market_data.types import INTERVALS, QUOTE_TTL_MS
from ..models import ASSETS, Settings
from .risk import RiskEngine

SCALE = 100_000_000
ACTIVE = ("PENDING", "PARTIAL")


def decimal(value) -> Decimal:
    return Decimal(str(value))


def units(value, rounding=ROUND_HALF_EVEN) -> int:
    result = int((decimal(value) * SCALE).to_integral_value(rounding=rounding))
    if not -(2**63) <= result < 2**63:
        raise ValueError("Value is outside the supported ledger range.")
    return result


def amount(value) -> Decimal:
    return Decimal(value) / SCALE


def floor_step(value: Decimal, step: Decimal) -> Decimal:
    return (value / step).to_integral_value(rounding=ROUND_DOWN) * step


class PaperLedger:
    def __init__(self, engine):
        self.engine = engine
        self.book = engine.book
        self.db = self.book.db
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript((Path(__file__).resolve().parents[1] / "migrations/001_paper_ledger.sql").read_text())
        if self.book.existed and not self.db.execute("SELECT 1 FROM paper_schema WHERE version=1").fetchone():
            backup = self.book.path.with_suffix(".pre-paper-v1.sqlite3")
            if not backup.exists():
                destination = sqlite3.connect(backup)
                try:
                    self.db.backup(destination)
                finally:
                    destination.close()
        with self.book.transaction():
            if not self.db.execute("SELECT 1 FROM paper_schema WHERE version=1").fetchone():
                self.migrate_legacy()
            self.db.execute(
                "UPDATE paper_orders SET status='CANCELLED',reserved=0,terminal_reason='Restart reconciliation' "
                "WHERE status IN ('PENDING','PARTIAL')"
            )
        self.risk = RiskEngine(self)

    def migrate_legacy(self):
        for row in self.book.accounts():
            self.db.execute("INSERT INTO paper_accounts VALUES (?,?,?,?)",
                            (row["currency"], units(row["cash"]), units(row["high_water"]), row["risk_halted"]))
        for row in self.book.positions():
            self.db.execute("INSERT INTO paper_positions VALUES (?,?,?,?,?)",
                            (row["symbol"], units(row["quantity"]),
                             units(decimal(row["entry"]) * decimal(row["quantity"])),
                             units(row["entry_fee"]), units(row["peak"])))
        for row in self.db.execute("SELECT * FROM fills ORDER BY id").fetchall():
            self.db.execute(
                "INSERT INTO paper_fills(id,symbol,time,side,quantity,price,fee,friction,pnl,reason) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                (row["id"], row["symbol"], row["time"], row["side"], units(row["quantity"]),
                 units(row["price"]), units(row["fee"]), units(row["friction"]),
                 units(row["pnl"]) if row["pnl"] is not None else None, row["reason"]),
            )
        self.db.execute("INSERT INTO paper_schema VALUES (1)")

    def accounts(self):
        return list(self.db.execute("SELECT * FROM paper_accounts ORDER BY currency DESC"))

    def positions(self):
        return list(self.db.execute("SELECT * FROM paper_positions ORDER BY symbol"))

    def open_orders(self):
        return self.db.execute("SELECT * FROM paper_orders WHERE status IN ('PENDING','PARTIAL') ORDER BY id").fetchall()

    def account(self, currency):
        return self.db.execute("SELECT * FROM paper_accounts WHERE currency=?", (currency,)).fetchone()

    def position(self, symbol):
        return self.db.execute("SELECT * FROM paper_positions WHERE symbol=?", (symbol,)).fetchone()

    def value(self, currency, at):
        value = Decimal(0)
        for position in self.positions():
            if ASSETS[position["symbol"]].currency != currency:
                continue
            quote = self.engine.quote(position["symbol"], at)
            if not quote:
                return None
            value += amount(position["quantity"]) * quote.bid
        return value

    def reserved(self, currency):
        return self.db.execute(
            "SELECT COALESCE(SUM(reserved),0) FROM paper_orders WHERE currency=? AND status IN ('PENDING','PARTIAL')",
            (currency,),
        ).fetchone()[0]

    def configure(self, settings: Settings):
        old = self.engine.settings
        with self.book.transaction():
            for account in self.accounts():
                currency = account["currency"]
                change = units(settings.capital(currency)) - units(old.capital(currency))
                if account["cash"] + change < self.reserved(currency):
                    raise ValueError(f"Insufficient unallocated {currency} to reduce capital.")
                self.db.execute(
                    "UPDATE paper_accounts SET cash=cash+?,high_water=max(0,high_water+?) WHERE currency=?",
                    (change, change, currency),
                )
                self.db.execute("UPDATE paper_daily_risk SET baseline=max(0,baseline+?),last_equity=max(0,last_equity+?) "
                                "WHERE currency=?", (change, change, currency))
            self.db.execute("UPDATE control SET config=? WHERE id=1", (settings.model_dump_json(),))

    def terminate(self, order_id, status, reason):
        self.db.execute("UPDATE paper_orders SET status=?,reserved=0,terminal_reason=? WHERE id=?",
                        (status, reason, order_id))

    def cancel(self, order_id, reason="Cancelled by user"):
        with self.book.transaction():
            order = self.db.execute("SELECT * FROM paper_orders WHERE id=?", (order_id,)).fetchone()
            if order is None:
                raise KeyError(order_id)
            if order["status"] in ACTIVE:
                self.terminate(order_id, "CANCELLED", reason)
            return self.order(order_id)

    def kill(self):
        with self.book.transaction():
            self.db.execute("UPDATE control SET halted=1 WHERE id=1")
            for row in self.open_orders():
                if row["side"] == "BUY":
                    self.terminate(row["id"], "CANCELLED", "Emergency stop")

    def pause_entries(self, reason):
        with self.book.transaction():
            for row in self.open_orders():
                if row["side"] == "BUY":
                    self.terminate(row["id"], "CANCELLED", reason)

    def expire(self, at):
        with self.db:
            self.db.execute("UPDATE paper_orders SET status='CANCELLED',reserved=0,terminal_reason='Order expired' "
                            "WHERE status IN ('PENDING','PARTIAL') AND expires_at < ?", (at,))

    def rules(self, symbol, kind):
        rules = self.engine.instrument_rules.get(symbol, {})
        lot = rules.get("MARKET_LOT_SIZE", {}) if kind == "MARKET" else {}
        standard = rules["LOT_SIZE"]
        step = decimal(lot.get("stepSize", 0)) or decimal(standard["stepSize"])
        minimum = max(decimal(standard["minQty"]), decimal(lot.get("minQty", 0)))
        maximum = min(decimal(standard["maxQty"]), decimal(lot.get("maxQty", 0)) or decimal(standard["maxQty"]))
        tick = decimal(rules["PRICE_FILTER"]["tickSize"])
        notional = decimal((rules.get("NOTIONAL") or rules.get("MIN_NOTIONAL") or {"minNotional": 0})["minNotional"])
        if step <= 0 or tick <= 0:
            raise ValueError("Venue instrument rules are unavailable.")
        return step, minimum, maximum, tick, notional

    def order(self, order_id):
        row = dict(self.db.execute("SELECT * FROM paper_orders WHERE id=?", (order_id,)).fetchone())
        return self.order_json(row)

    @staticmethod
    def order_json(row):
        result = dict(row)
        for key in ("quantity", "remaining", "reserved", "limit_price"):
            if result[key] is not None:
                result[key] = float(amount(result[key]))
        result.pop("request_body")
        result.pop("request_key")
        return result

    def history(self):
        return [self.order_json(row) for row in self.db.execute("SELECT * FROM paper_orders ORDER BY id DESC LIMIT 100")]

    def record_quote(self, order_id, quote, at, fill_id=None):
        """Allow an isolated research ledger to retain execution evidence."""

    def buy_room(self, currency, account, exposure, held_value, price, quote):
        equity = amount(account["cash"]) + exposure
        cash = amount(account["cash"] - self.reserved(currency))
        settings = self.engine.settings
        rate = decimal(settings.fee_bps) / 10_000
        return min(equity * decimal(settings.allocation_pct) / 100 - held_value,
                   equity * decimal(settings.max_exposure_pct) / 100 - exposure,
                   cash / (1 + rate), self.risk.trade_budget(equity, price, quote) - held_value)

    def trade_plan(self, symbol, quote, signal, pending, at):
        if self.engine.halted:
            return {"action": "WAIT", "reason": "Emergency stop is active."}
        if (quote is None or not quote.current(at) or quote.symbol != symbol or
                not -1000 <= at - quote.event_time + quote.clock_offset_ms < QUOTE_TTL_MS or
                not 0 < quote.bid < quote.ask or min(quote.bid_size, quote.ask_size) <= 0):
            return {"action": "WAIT", "reason": "No fresh real-time quote for this asset."}
        if pending:
            return {"action": "WAIT", "reason": "A simulated order is already active for this asset."}
        position = self.position(symbol)
        hour = INTERVALS["1h"]
        hour_start = at // hour * hour
        signal_action = (signal["action"] if signal and signal.get("data_quality") == "OK"
                         and signal.get("timeframe") == "1h" and signal["time"] == hour_start - hour else None)
        if position is None and signal_action != "BUY":
            reason = "Waiting for a current signal from a closed hourly candle."
            if signal_action:
                reason = "The latest hourly signal does not call for a buy."
            elif ASSETS[symbol].provider != "Binance":
                reason = "Strategy entry plans are available for crypto."
            return {"action": "WAIT", "reason": reason}
        try:
            step, minimum, maximum, tick, minimum_notional = self.rules(symbol, "MARKET")
        except (KeyError, ValueError):
            return {"action": "WAIT", "reason": "Venue instrument rules are unavailable."}

        settings = self.engine.settings
        deadline = min(min(quote.received_at, quote.event_time - quote.clock_offset_ms) + QUOTE_TTL_MS,
                       hour_start + hour)
        plan = {"quote_time": quote.event_time, "valid_for_ms": deadline - at, "expires_at": deadline,
                "price_digits": max(2, -tick.normalize().as_tuple().exponent)}
        if position:
            quantity = amount(position["quantity"])
            entry = amount(position["cost"]) / quantity
            peak = max(amount(position["peak"]), quote.bid)
            reason = settings.exit_reason(float(quote.bid), float(entry), float(peak))
            if self.engine.bot_mode == "STOPPED":
                reason = None
            if reason or signal_action == "SELL":
                sell_price = self.adjusted(quote.bid, "SELL", tick)
                sell_quantity = min(maximum, floor_step(quantity, step))
                if sell_quantity > 0 and sell_quantity >= minimum and sell_quantity * quote.bid >= minimum_notional:
                    plan.update(action="SELL", reason=reason or "The latest hourly signal calls for a sell.",
                                sell_price=float(sell_price), sell_quantity=float(sell_quantity))
                else:
                    plan.update(action="HOLD", reason="Order does not meet the venue lot size or minimum notional.")
            else:
                plan.update(action="HOLD", reason="Keep monitoring the existing simulated position.")
        else:
            currency = ASSETS[symbol].currency
            exposure = self.value(currency, at)
            if exposure is None:
                return {"action": "WAIT", "reason": "A holding in this account has no fresh quote."}
            blocked = self.risk.entry(symbol, quote, exposure, at, preview=True)
            if blocked:
                return {"action": "WAIT", "reason": blocked}
            entry = self.adjusted(quote.ask, "BUY", tick)
            room = self.buy_room(currency, self.account(currency), exposure, Decimal(0), entry, quote)
            quantity = min(maximum, floor_step(max(Decimal(0), room) / entry, step))
            if quantity <= 0 or quantity < minimum or quantity * quote.ask < minimum_notional:
                return {"action": "WAIT", "reason": "The available trade budget is below the venue minimum."}
            fee = units(quantity * entry * decimal(settings.fee_bps) / 10_000, ROUND_CEILING)
            plan.update(action="BUY", reason="The latest hourly signal calls for a buy.",
                        total=float(amount(units(quantity * entry) + fee)))
            peak = quote.bid
        stop, target, trailing = settings.exit_levels(float(entry), float(peak))
        # Estimate one complete exit at a trigger bid. Real fills can be partial or gap.
        basis = (amount(position["cost"] + position["entry_fee"]) if position
                 else amount(units(quantity * entry) + fee))

        def exit_net(trigger):
            notional = quantity * self.adjusted(decimal(trigger), "SELL", tick)
            exit_fee = units(notional * decimal(settings.fee_bps) / 10_000, ROUND_CEILING)
            return float(amount(units(notional) - exit_fee) - basis)

        plan["net_at_stop"] = exit_net(max(stop, trailing or 0))
        plan["net_at_target"] = exit_net(target)
        return dict(plan, entry=float(entry), quantity=float(quantity), stop_loss=stop, take_profit=target,
                    trailing_stop=trailing)

    def submit(self, symbol, side, kind, quantity, limit, request_key, at, reason):
        body = json.dumps([symbol, side, kind, str(quantity.normalize()) if quantity else None,
                           str(limit.normalize()) if limit else None, reason])
        currency = ASSETS[symbol].currency
        with self.book.transaction():
            old = self.db.execute("SELECT id,request_body FROM paper_orders WHERE request_key=?", (request_key,)).fetchone()
            if old:
                if old["request_body"] != body:
                    raise ValueError("Idempotency key was already used for a different order.")
                return self.order(old["id"])
            if self.engine.halted:
                raise ValueError("Emergency stop is active.")
            quote = self.engine.quote(symbol, at)
            if not quote:
                raise ValueError("No fresh real-time quote for this asset.")
            account = self.account(currency)
            position = self.position(symbol)
            try:
                step, minimum, maximum, tick, minimum_notional = self.rules(symbol, kind)
            except KeyError as exc:
                raise ValueError("Venue instrument rules are unavailable.") from exc
            if kind == "LIMIT" and (limit is None or limit != floor_step(limit, tick)) or kind == "MARKET" and limit is not None:
                raise ValueError("Limit price must follow the venue tick size.")
            if self.db.execute("SELECT 1 FROM paper_orders WHERE symbol=? AND status IN ('PENDING','PARTIAL')",
                               (symbol,)).fetchone():
                raise ValueError("A simulated order is already active for this asset.")
            rate = decimal(self.engine.settings.fee_bps) / 10_000
            reserve = 0
            reference = limit if limit is not None else (quote.ask if side == "BUY" else quote.bid)
            if side == "BUY":
                exposure = self.value(currency, at)
                blocked = self.risk.entry(symbol, quote, exposure, at)
                if blocked:
                    raise ValueError(blocked)
                held_value = amount(position["quantity"]) * quote.bid if position else Decimal(0)
                price = reference if kind == "LIMIT" else self.adjusted(quote.ask, "BUY", tick)
                room = self.buy_room(currency, account, exposure, held_value, price, quote)
                qty = quantity if quantity is not None else min(maximum, floor_step(max(Decimal(0), room) / price, step))
                if qty * price > room:
                    raise ValueError("Order exceeds available cash or risk limits.")
                reserve = units((qty * price if kind == "LIMIT" else room) * (1 + rate), ROUND_DOWN)
            else:
                if position is None:
                    raise ValueError("A sell requires an open position.")
                held = amount(position["quantity"])
                qty = quantity if quantity is not None else min(maximum, floor_step(held, step))
                if qty > held:
                    raise ValueError("Sell quantity exceeds the open position.")
            if qty < minimum or qty > maximum or qty != floor_step(qty, step) or qty * reference < minimum_notional:
                raise ValueError("Order does not meet the venue lot size or minimum notional.")
            eligible = at + self.engine.settings.latency_ms
            row = self.db.execute(
                "INSERT INTO paper_orders(request_key,request_body,symbol,currency,side,kind,quantity,remaining,"
                "reserved,limit_price,created_at,eligible_at,expires_at,status,reason) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,'PENDING',?)",
                (request_key, body, symbol, currency, side, kind, units(qty), units(qty), reserve,
                 units(limit) if limit is not None else None, at, eligible, eligible + 30_000 if kind == "MARKET" else None, reason),
            )
            self.record_quote(row.lastrowid, quote, at)
            return self.order(row.lastrowid)

    def adjusted(self, quote_price, side, tick):
        slip = decimal(self.engine.settings.slippage_bps) / 10_000
        multiplier = 1 + slip if side == "BUY" else 1 - slip
        rounding = ROUND_CEILING if side == "BUY" else ROUND_DOWN
        return (quote_price * multiplier / tick).to_integral_value(rounding=rounding) * tick

    def on_quote(self, quote, at):
        if not self.engine.quote(quote.symbol, at):
            return
        exposure = self.value(quote.currency, at)
        if exposure is not None:
            with self.book.transaction():
                self.risk.observe(quote.currency, exposure, at)
        if self.engine.halted:
            return
        queue = self.db.execute("SELECT id FROM paper_orders WHERE symbol=? AND status IN ('PENDING','PARTIAL')",
                                (quote.symbol,)).fetchall()
        if queue:
            with self.book.transaction():
                for item in queue:
                    order = self.db.execute("SELECT * FROM paper_orders WHERE id=?", (item["id"],)).fetchone()
                    if order["status"] in ACTIVE:
                        self.match(order, quote, at)
        if self.engine.bot_mode != "STOPPED":
            self.protect(quote, at)

    def protect(self, quote, at):
        position = self.position(quote.symbol)
        if position is None:
            return
        peak = max(position["peak"], units(quote.bid))
        if peak != position["peak"]:
            with self.db:
                self.db.execute("UPDATE paper_positions SET peak=? WHERE symbol=?", (peak, quote.symbol))
        entry = amount(position["cost"]) / amount(position["quantity"])
        reason = self.engine.settings.exit_reason(float(quote.bid), float(entry), float(amount(peak)))
        if not reason:
            return
        existing = next((order for order in self.open_orders() if order["symbol"] == quote.symbol), None)
        if existing and existing["side"] == "SELL" and existing["kind"] == "MARKET":
            return
        if existing:
            self.cancel(existing["id"], reason)
        try:
            self.submit(quote.symbol, "SELL", "MARKET", None, None,
                        f"protect:{quote.symbol}:{quote.event_time}:{quote.sequence}", at, reason)
        except ValueError as exc:
            latest = self.db.execute("SELECT time FROM system_events WHERE event_type='PROTECTIVE_REJECTION' "
                                     "AND symbol=? ORDER BY id DESC LIMIT 1", (quote.symbol,)).fetchone()
            if not latest or at - latest["time"] >= 30_000:
                self.risk.event(at, "PROTECTIVE_REJECTION", str(exc), quote.symbol)

    def match(self, order, quote, at):
        if order["expires_at"] is not None and at > order["expires_at"]:
            self.terminate(order["id"], "CANCELLED", "Order expired")
            return
        if min(quote.received_at, quote.event_time - quote.clock_offset_ms) < order["eligible_at"]:
            return
        quote_id = f"{quote.source}:{quote.event_time}:{quote.sequence}"
        if self.db.execute("SELECT 1 FROM paper_fills WHERE order_id=? AND quote_id=?", (order["id"], quote_id)).fetchone():
            return
        step, minimum, maximum, tick, minimum_notional = self.rules(order["symbol"], order["kind"])
        buy = order["side"] == "BUY"
        observed = quote.ask if buy else quote.bid
        price = self.adjusted(observed, order["side"], tick)
        if order["limit_price"] is not None:
            limit = amount(order["limit_price"])
            # A touch alone is insufficient. Require a tradable price through the limit.
            if (buy and (observed >= limit or price > limit)) or (not buy and (observed <= limit or price < limit)):
                return
        rate = decimal(self.engine.settings.fee_bps) / 10_000
        capacity = min(amount(order["remaining"]), (quote.ask_size if buy else quote.bid_size) * Decimal("0.10"))
        if buy:
            account = self.account(order["currency"])
            exposure = self.value(order["currency"], at)
            blocked = self.risk.entry(order["symbol"], quote, exposure, at)
            if blocked:
                self.terminate(order["id"], "REJECTED", blocked)
                return
            equity = amount(account["cash"]) + exposure
            position = self.position(order["symbol"])
            held_value = amount(position["quantity"]) * quote.bid if position else Decimal(0)
            settings = self.engine.settings
            room = min(equity * decimal(settings.max_exposure_pct) / 100 - exposure,
                       equity * decimal(settings.allocation_pct) / 100 - held_value,
                       self.risk.trade_budget(equity, price, quote) - held_value)
            capacity = min(capacity, room / price, amount(order["reserved"]) / (price * (1 + rate)))
        qty = floor_step(max(Decimal(0), capacity), step)
        if qty < minimum or qty * price < minimum_notional:
            return
        count, notional = units(qty), units(qty * price)
        fee = units(qty * price * rate, ROUND_CEILING)
        debit = notional + fee
        if buy and debit > order["reserved"]:
            return
        pnl = self.apply_fill(order, count, notional, fee, quote)
        fill = self.db.execute(
            "INSERT INTO paper_fills(order_id,symbol,time,received_at,quote_id,side,quantity,price,fee,friction,pnl,reason) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (order["id"], order["symbol"], quote.event_time, quote.received_at, quote_id, order["side"],
             count, units(price), fee, units(abs(price - observed) * qty), pnl, order["reason"]),
        )
        self.record_quote(order["id"], quote, at, fill.lastrowid)
        remaining = order["remaining"] - count
        self.db.execute("UPDATE paper_orders SET remaining=?,reserved=?,status=? WHERE id=?",
                        (remaining, order["reserved"] - debit if buy and remaining else 0,
                         "PARTIAL" if remaining else "FILLED", order["id"]))

    def apply_fill(self, order, count, notional, fee, quote):
        symbol = order["symbol"]
        position = self.position(symbol)
        pnl = None
        if order["side"] == "BUY":
            self.db.execute(
                "INSERT INTO paper_positions VALUES (?,?,?,?,?) ON CONFLICT(symbol) DO UPDATE SET "
                "quantity=quantity+excluded.quantity,cost=cost+excluded.cost,entry_fee=entry_fee+excluded.entry_fee,"
                "peak=max(peak,excluded.peak)", (symbol, count, notional, fee, units(quote.bid)),
            )
            change = -notional - fee
        else:
            change = notional - fee
            if count == position["quantity"]:
                cost, entry_fee = position["cost"], position["entry_fee"]
                self.db.execute("DELETE FROM paper_positions WHERE symbol=?", (symbol,))
            else:
                cost = position["cost"] * count // position["quantity"]
                entry_fee = position["entry_fee"] * count // position["quantity"]
                self.db.execute("UPDATE paper_positions SET quantity=quantity-?,cost=cost-?,entry_fee=entry_fee-? WHERE symbol=?",
                                (count, cost, entry_fee, symbol))
            pnl = change - cost - entry_fee
        self.db.execute("UPDATE paper_accounts SET cash=cash+? WHERE currency=?", (change, order["currency"]))
        return pnl

    def snapshot(self, at):
        accounts = []
        for row in self.accounts():
            cash, exposure = amount(row["cash"]), self.value(row["currency"], at)
            equity = cash + exposure if exposure is not None else None
            high = amount(row["high_water"])
            symbols = tuple(symbol for symbol, asset in ASSETS.items() if asset.currency == row["currency"])
            placeholders = ",".join("?" for _ in symbols)
            realized = self.db.execute(f"SELECT COALESCE(SUM(pnl),0) FROM paper_fills WHERE symbol IN ({placeholders})",
                                       symbols).fetchone()[0]
            accounts.append(dict(row) | {"cash": float(cash), "high_water": float(amount(row["high_water"])),
                                        "available": float(cash - amount(self.reserved(row["currency"]))),
                                        "equity": float(equity) if equity is not None else None,
                                        "realized": float(amount(realized)),
                                        "drawdown_pct": float(100 * max(Decimal(0), high - equity) / high)
                                        if equity is not None and high else None})
        positions = []
        for row in self.positions():
            quote = self.engine.quote(row["symbol"], at)
            qty, cost, fee = amount(row["quantity"]), amount(row["cost"]), amount(row["entry_fee"])
            positions.append({"symbol": row["symbol"], "quantity": float(qty), "entry": float(cost / qty),
                              "mark": float(quote.bid) if quote else None,
                              "unrealized": float(qty * quote.bid - cost - fee) if quote else None})
        fills = []
        for raw in self.db.execute("SELECT * FROM paper_fills ORDER BY id DESC LIMIT 100"):
            row = dict(raw)
            for field in ("quantity", "price", "fee", "friction", "pnl"):
                if row[field] is not None:
                    row[field] = float(amount(row[field]))
            fills.append(row)
        return accounts, positions, fills

    def equity_history(self, currency, limit):
        rows = self.db.execute("SELECT time,equity,high_water FROM paper_equity_points "
                               "WHERE currency=? ORDER BY time DESC LIMIT ?", (currency, limit)).fetchall()
        return [{"time": row["time"], "equity": float(amount(row["equity"])),
                 "drawdown_pct": 100 * max(0, row["high_water"] - row["equity"]) / row["high_water"]
                 if row["high_water"] else 0.0} for row in reversed(rows)]
