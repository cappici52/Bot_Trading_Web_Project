"""Prospective quote observations. No calls to the order ledger or broker."""
import asyncio

from .engine import now_ms
from .market_data.binance import SOURCE, SYMBOLS, VENUE
from .market_data.types import QUOTE_TTL_MS
from .models import Bar

FIVE = 300_000
HOUR = 12 * FIVE
BASE = 1000
TOTAL = 0.25 * BASE
DIRECTION = 0.15 * BASE


def aggregate(minutes, count, end):
    span = count * 60000
    end = end // span * span
    data = {b.time: b for b in minutes if b.time < end}
    rows = []
    while True:
        batch = [data.get(end - span + i * 60000) for i in range(count)]
        if not all(batch):
            break
        rows.append(Bar(end-span, batch[0].open, max(b.high for b in batch), min(b.low for b in batch),
                        batch[-1].close, sum(b.volume for b in batch)))
        end -= span
    return rows[::-1]


def candidates(bars, frame, end, tick):
    width = HOUR if frame == "1h" else FIVE * 3
    if len(bars) < 15 or bars[-1].time != end - width:
        return
    start = len(bars) - 1
    while start and bars[start].time - bars[start-1].time == width:
        start -= 1
    bars = bars[start:]
    if len(bars) < 15:
        return
    atr = up = down = 0
    for i, (prev, b) in enumerate(zip(bars, bars[1:]), 1):
        tr = max(prev.close, b.high) - min(prev.close, b.low)
        def smooth(old, value):
            return old + value / 14 if i <= 14 else (13 * old + value) / 14
        atr = smooth(atr, tr)
        up = smooth(up, max(0, b.close - prev.close))
        down = smooth(down, max(0, prev.close - b.close))
    if atr <= 0:
        return
    low, high = min(b.low for b in bars[-15:]), max(b.high for b in bars[-15:])
    for side, sign, anchor in [('BUY', 1, low), ('SELL', -1, high)]:
        for zone in (1, 2):
            level = anchor + sign * (max(tick, atr / 2) if zone == 1 else 0)
            level = round(int(level / tick + .5) * tick, 8)
            risk = round(max(1, int(atr / tick + .5)) * tick, 8)
            if sign * ((low + high)/2 - level) <= 0 or level <= 2 * risk:
                continue
            rsi = 100 * up / (up + down) if up + down else 50
            yield (frame, end, end + width, side, zone, level, risk), (atr, rsi, low, high, bars[-1])


def initial_score(plan, metrics, q, settings):
    """Mirror scan.ts once at creation, before any confirmation or outcome."""
    _, _, _, side, _, level, risk = plan
    atr, rsi, low, high, last = metrics
    buy = side == "BUY"
    sign = 1 if buy else -1
    bid, ask = float(q.bid), float(q.ask)
    stop, tp1, tp2 = (round(level + sign * k * risk, 8) for k in (-1, 1, 2))
    costs = ((level + max(stop, tp2)) * (settings.fee_bps + settings.slippage_bps) / 10000
             + max(ask - bid, level * settings.spread_bps / 10000))
    score = (30 * (abs((ask if buy else bid) - level) <= atr / 4)
             + 20 * (rsi <= 45 if buy else rsi >= 55)
             + 20 * (sign * (last.close - last.open) > 0)
             + 15 * (risk > costs)
             + 15 * (tp1 <= high if buy else tp1 >= low))
    return score, atr, rsi, costs, bid, ask, q.event_time


def block_reason(rows, side, risk):
    if any(r["side"] != side for r in rows):
        return "No hedge"
    heat = sum(r["budget"] for r in rows if not r["protected"])
    if heat + risk > TOTAL:
        return "Total heat"
    if heat + risk > DIRECTION:
        return "Directional heat"
    return ""


class Observations:
    def __init__(self, engine):
        self.engine = engine
        self.db = engine.book.db
        self.seen = {}
        self.last = {}
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS setup_observations (
                id INTEGER PRIMARY KEY, symbol TEXT, frame TEXT, anchor INTEGER, expires INTEGER,
                side TEXT, zone INTEGER, level REAL, risk REAL, created INTEGER, status TEXT,
                reason TEXT DEFAULT '', regime TEXT, budget REAL, quantity REAL, entry REAL,
                opened INTEGER, exit REAL, closed INTEGER, pnl REAL, fee REAL, slip REAL,
                protected INTEGER DEFAULT 0, eligible INTEGER, sequence INTEGER, exit_reason TEXT,
                UNIQUE(symbol,frame,anchor,side,zone)
            );
            CREATE INDEX IF NOT EXISTS setup_active ON setup_observations(symbol,status);
            CREATE TABLE IF NOT EXISTS setup_forecasts (
                id INTEGER PRIMARY KEY, score INTEGER NOT NULL, atr REAL, rsi REAL, costs REAL,
                bid REAL, ask REAL, event_time INTEGER
            );
            CREATE TABLE IF NOT EXISTS setup_gaps (
                id INTEGER PRIMARY KEY, detected INTEGER, last_quote INTEGER, detail TEXT
            );
            CREATE TABLE IF NOT EXISTS setup_liquidity (
                id INTEGER PRIMARY KEY, sequence INTEGER, bid_depth REAL, ask_depth REAL,
                imbalance REAL, spread_bps REAL, minute INTEGER, delta REAL
            );
            CREATE TABLE IF NOT EXISTS setup_context (
                id INTEGER PRIMARY KEY, funding REAL, funding_time INTEGER, interest REAL,
                interest_time INTEGER, fed_risk TEXT, delta_z REAL
            );
            CREATE TABLE IF NOT EXISTS setup_evidence (
                id INTEGER PRIMARY KEY, confirmed INTEGER, confirmation_close REAL, aligned INTEGER,
                entry_time INTEGER, entry_seq INTEGER, entry_bid TEXT, entry_ask TEXT,
                exit_time INTEGER, exit_seq INTEGER, exit_bid TEXT, exit_ask TEXT
            );
            UPDATE setup_observations SET status='CANCELLED', reason='Restart'
                WHERE status IN ('WAIT','READY','OPEN','EXIT');
        """)

    def cancel(self, symbol, reason, at):
        with self.db:
            if reason == "Feed gap":
                last = self.last[symbol]
                failure, detail = getattr(self.engine, "binance_failure", (0, ""))
                if failure < last:
                    detail = "No fresh quote" if self.engine.feeds[SOURCE] == "Connected" else self.engine.feeds[SOURCE]
                self.db.execute("INSERT INTO setup_gaps SELECT id,?,?,? FROM setup_observations "
                                "WHERE symbol=? AND status IN ('WAIT','READY','OPEN','EXIT')",
                                (at, last, detail, symbol))
            self.db.execute("UPDATE setup_observations SET status='CANCELLED', reason=? "
                            "WHERE symbol=? AND status IN ('WAIT','READY','OPEN','EXIT')", (reason, symbol))
        self.last.pop(symbol, None)

    def observe(self, q, at):
        symbol = q.symbol
        if (symbol not in SYMBOLS or q.source != SOURCE or q.venue != VENUE or q.currency != 'USDT'
                or not q.current(at) or not -1000 <= at - q.event_time + q.clock_offset_ms <= QUOTE_TTL_MS
                or not 0 < q.bid < q.ask or min(q.bid_size, q.ask_size) <= 0):
            self.expire_feed(symbol, at)
            return
        # Polling the same quote must never extend the freshness window.
        stamp = min(q.received_at, q.event_time - q.clock_offset_ms)
        self.expire_feed(symbol, stamp)
        self.last[symbol] = stamp
        with self.db:
            self.advance(q, at)
            end = at // FIVE * FIVE
            if (self.seen.get(symbol) == end or self.engine.candles_closed.get((symbol, "1m")) != at // 60000 * 60000 - 60000
                    or self.engine.candles_closed.get((symbol, "1h")) != at // HOUR * HOUR - HOUR):
                return
            rules = self.engine.instrument_rules.get(symbol, {})
            if not rules.get("PRICE_FILTER"):
                return
            tick = float(rules["PRICE_FILTER"]["tickSize"])
            if tick <= 0:
                return
            minutes = self.engine.book.market_bars(SOURCE, symbol, "1m", 1000, end)
            short = aggregate(minutes, 5, end)
            if len(short) < 2:
                return
            if at - end < 30000:
                self.confirm(q, short[-2], short[-1], end, at)
            for frame, width in (("1h", HOUR), ("15m", 3*FIVE)):
                anchor = end // width * width
                bars = (self.engine.book.market_bars(SOURCE, symbol, frame, 1000, anchor)
                        if frame == "1h" else aggregate(minutes, 15, anchor))
                for plan, metrics in candidates(bars, frame, anchor, tick):
                    inserted = self.db.execute("INSERT OR IGNORE INTO setup_observations "
                                    "(symbol,frame,anchor,expires,side,zone,level,risk,created,status) "
                                    "VALUES (?,?,?,?,?,?,?,?,?,'WAIT')", (symbol, *plan, at))
                    if inserted.rowcount:
                        self.db.execute("INSERT INTO setup_forecasts VALUES (?,?,?,?,?,?,?,?)",
                                        (inserted.lastrowid, *initial_score(plan, metrics, q, self.engine.settings)))
                        depth = self.engine.liquidity(q, at)
                        flow = (depth or {}).get("flow") or {}
                        if self.engine.context:
                            context = self.engine.context.snapshot(symbol, at)
                            rate, oi = context["funding"] or {}, context["interest"] or {}
                            self.db.execute("INSERT INTO setup_context VALUES (?,?,?,?,?,?,?)",
                                            (inserted.lastrowid, rate.get("value"), rate.get("at"), oi.get("value"),
                                             oi.get("at"), context["risk"], flow.get("z")))
                        if depth:
                            self.db.execute("INSERT INTO setup_liquidity VALUES (?,?,?,?,?,?,?,?)",
                                            (inserted.lastrowid, q.sequence, depth["bid_depth"], depth["ask_depth"],
                                             depth["imbalance"], depth["spread_bps"], flow.get("minute"), flow.get("delta")))
            self.seen[symbol] = end

    def expire_feed(self, symbol, at):
        if symbol in self.last and (self.engine.halted or at - self.last[symbol] > QUOTE_TTL_MS):
            self.cancel(symbol, "Halted" if self.engine.halted else "Feed gap", at)

    def confirm(self, q, prev, bar, end, at):
        s = self.engine.settings
        for r in self.db.execute("SELECT * FROM setup_observations WHERE symbol=? AND status='WAIT' "
                                 "AND created<=? AND expires>?", (q.symbol, bar.time, at)).fetchall():
            sign = 1 if r["side"] == "BUY" else -1
            level, risk = r["level"], r["risk"]
            if bar.low > level + .25*risk or bar.high < level - .25*risk:
                continue
            if (sign * (bar.close-bar.open) <= 0 or sign * (prev.close-prev.open) >= 0 or
                    sign * (bar.close-prev.open) < 0 or sign * (bar.open-prev.close) > 0 or
                    sign * (bar.close-level) < 0):
                continue
            signal = self.engine.signals.get(q.symbol, {})
            mode = signal.get("regime", "Unknown") if signal.get("time") == end//HOUR*HOUR-HOUR else "Unknown"
            features = signal.get("indicators", {})
            aligned = (mode != "Unknown" and signal.get("data_quality") == "OK"
                       and features.get("adx", 0) >= 25 and "ema_20" in features and "ema_50" in features
                       and sign*(features["ema_20"] - features["ema_50"]) > 0
                       and sign*(bar.close - features["ema_20"]) > 0)
            self.db.execute("INSERT INTO setup_evidence(id,confirmed,confirmation_close,aligned) VALUES (?,?,?,?)",
                            (r["id"], at, bar.close, int(aligned)))
            self.db.execute("UPDATE setup_observations SET status='READY', eligible=?, sequence=?, "
                            "regime=?,fee=?,slip=?,budget=? WHERE id=?",
                            (at+s.latency_ms,q.sequence,mode,s.fee_bps/10000,s.slippage_bps/10000,
                             BASE*min(5,s.risk_per_trade_pct)/100,r["id"]))

    def advance(self, q, at):
        rows = self.db.execute("SELECT * FROM setup_observations WHERE symbol=? "
                               "AND status IN ('WAIT','READY','OPEN','EXIT') ORDER BY id", (q.symbol,)).fetchall()
        for r in rows:
            sign = 1 if r["side"] == "BUY" else -1
            ref = float(q.bid if sign == 1 else q.ask)
            status, risk, ident = r["status"], r["risk"], r["id"]
            if status in ("WAIT","READY") and (at >= r["expires"] or sign*(ref-r["level"]) <= -risk):
                self.db.execute("UPDATE setup_observations SET status='CANCELLED',reason=? WHERE id=?",
                                ("Expired" if at >= r["expires"] else "Outside stop", ident))
                continue
            if status in ("READY","EXIT") and (q.sequence <= r["sequence"] or
                    min(q.received_at, q.event_time-q.clock_offset_ms) < r["eligible"]):
                continue
            if status == "READY":
                entry = float(q.ask if sign == 1 else q.bid) * (1+sign*r["slip"])
                fee = r["fee"]
                cost = entry * (fee + r["slip"]) * 2 + float(q.ask-q.bid)
                size = min(r["budget"]/(risk+cost), BASE/entry)
                if abs(entry-r["level"]) > risk/2 or risk <= cost or size > float(q.ask_size if sign==1 else q.bid_size):
                    self.db.execute("UPDATE setup_observations SET status='REJECTED',reason='Entry guard' WHERE id=?", (ident,))
                    continue
                active = self.db.execute("SELECT * FROM setup_observations WHERE status IN ('OPEN','EXIT') AND reason=''").fetchall()
                reason = block_reason(active, r["side"], r["budget"])
                self.db.execute("UPDATE setup_evidence SET entry_time=?,entry_seq=?,entry_bid=?,entry_ask=? WHERE id=?",
                                (q.event_time,q.sequence,str(q.bid),str(q.ask),ident))
                self.db.execute("UPDATE setup_observations SET status='OPEN',reason=?,entry=?,opened=?,quantity=? WHERE id=?",
                                (reason,entry,at,size,ident))
            elif status == "OPEN":
                move = sign * (ref-r["entry"])
                if move >= risk and not r["protected"]:
                    self.db.execute("UPDATE setup_observations SET protected=1 WHERE id=?", (ident,))
                threshold = r["entry"] * (2*r["fee"]+r["slip"]) if r["protected"] else -risk
                reason = ("TP2" if move >= 2*risk else ("BE" if r["protected"] else "SL") if move <= threshold
                          else "Timeout" if at-r["opened"] >= 8*HOUR else None)
                if reason:
                    self.db.execute("UPDATE setup_observations SET status='EXIT',eligible=?,sequence=?,exit_reason=? WHERE id=?",
                                    (at+self.engine.settings.latency_ms,q.sequence,reason,ident))
            elif status == "EXIT" and r["quantity"] <= float(q.bid_size if sign == 1 else q.ask_size):
                price = ref * (1-sign*r["slip"])
                net = (sign*(price-r["entry"]) - r["fee"]*(price+r["entry"]))*r["quantity"]
                self.db.execute("UPDATE setup_evidence SET exit_time=?,exit_seq=?,exit_bid=?,exit_ask=? WHERE id=?",
                                (q.event_time,q.sequence,str(q.bid),str(q.ask),ident))
                self.db.execute("UPDATE setup_observations SET status='CLOSED',exit=?,closed=?,pnl=? WHERE id=?",
                                (price,at,net,ident))

    async def run(self):
        while True:
            at = now_ms()
            for symbol in SYMBOLS:
                q = self.engine.quote(symbol, at)
                if not self.engine.halted and q and self.engine.feeds[SOURCE] == "Connected":
                    self.observe(q, at)
                else:
                    self.expire_feed(symbol, at)
            await asyncio.sleep(.5)
