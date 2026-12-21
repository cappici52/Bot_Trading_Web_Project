"""Explanations and observed round trips, separate from execution decisions."""
import json

from .accuracy import interval
from .decisions import swing_frame
from .model_research import BUY_CUTOFF
from .paper.ledger import amount


def entry_checks(bars, strategy, regime, mode, ml_score):
    if regime in ("Waiting", "Warm-up"):
        return []
    if regime == "High volatility":
        return [{"rule":"ATR / close ≤ 4%", "passed":False}]
    row = swing_frame(bars).iloc[-1]
    effective = ("trend" if regime == "Trending" else "reversion") if strategy == "regime" else strategy
    checks = [("ATR / close ≤ 4%", row.atr / row.close <= .04)]
    if effective == "trend":
        checks += [("EMA 12 > EMA 26", row.ema_fast > row.ema_slow),
                   ("MACD > signal", row.macd > row.macd_signal)]
        if regime == "Trending":
            checks.append(("Close > EMA 50 > EMA 200", row.close > row.ema_50 > row.ema_200))
    elif effective == "reversion":
        checks += [("Close below lower Bollinger band", row.close < row.bb_low), ("RSI < 35", row.rsi < 35)]
    else:
        checks += [("10-bar momentum > 0.2%", row.momentum > .002), ("52 < RSI < 75", 52 < row.rsi < 75)]
    if mode == "hybrid":
        checks.append(("Model entry filter", ml_score is not None and ml_score >= BUY_CUTOFF))
    return [{"rule":name, "passed":bool(ok)} for name,ok in checks]


def history(db, symbol, strategy, model, regime):
    """Match the automatic entry at the recorded decision time, never infer missing tags."""
    outcomes = []
    held = net = 0
    entry_id = opened = None
    valid = False
    fills = db.execute("""
        SELECT f.side,f.quantity,f.time,f.pnl,f.order_id,f.reason,o.request_key,o.created_at
        FROM paper_fills f LEFT JOIN paper_orders o ON o.id=f.order_id
        WHERE f.symbol=? ORDER BY f.id
    """, (symbol,))
    for fill in fills:
        key = fill["request_key"] or ""
        if fill["side"] == "BUY":
            if not held:
                entry_id, opened, net = fill["order_id"], fill["time"], 0
                valid = False
                prefix = f"swing:{symbol}:1h:"
                if key.startswith(prefix) and key[len(prefix):].isdigit() and fill["reason"] != "Manual paper order":
                    signal = db.execute("""
                        SELECT payload FROM paper_signals WHERE symbol=? AND timeframe='1h'
                        AND source='Binance' AND candle_time=? AND strategy=? AND model_version=?
                    """, (symbol,key[len(prefix):],strategy,model)).fetchone()
                    if signal:
                        data = json.loads(signal["payload"])
                        valid = (data.get("action") == "BUY" and data.get("regime") == regime
                                 and data.get("recorded_at") == fill["created_at"]
                                 and data.get("risk_checks",{}).get("passed") is True)
            held += fill["quantity"]
            valid = valid and entry_id == fill["order_id"]
        else:
            held -= fill["quantity"]
            valid = (valid and fill["pnl"] is not None and fill["reason"] != "Manual paper order"
                     and key.startswith((f"protect:{symbol}:", f"swing:{symbol}:1h:")))
            if valid:
                net += fill["pnl"]
            if not held and valid:
                outcomes.append({"opened":opened,"pnl":float(amount(net))})
    ci = interval(outcomes)
    count = len(outcomes)
    return {"count":count, "wins":sum(r["pnl"] > 0 for r in outcomes),
            "losses":sum(r["pnl"] < 0 for r in outcomes),
            "mean":sum(r["pnl"] for r in outcomes)/count if count else None,
            "ci":ci, "days":len({r["opened"]//86400000 for r in outcomes})}
