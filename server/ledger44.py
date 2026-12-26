"""Read-only, independent fixed-point reconciliation for the paper studies."""
from collections import Counter
from contextlib import closing
from decimal import Decimal, ROUND_CEILING
import json
import sqlite3
from .strategy_forward import open_readonly, ROOT as SHADOW, ROLES

DATA = SHADOW.parent
ROOT = DATA/"phase44"
SCALE = 100_000_000


def reconcile(db):
    db.execute("BEGIN")
    cfg = json.loads(db.execute("SELECT config FROM control WHERE id=1").fetchone()[0],parse_float=Decimal)
    cash = int(cfg["usdt_capital"]*SCALE)
    rate = Decimal(cfg["fee_bps"])/10000
    positions,issues = {},Counter()
    filled = Counter()
    count = fees = realized = friction = 0
    records = db.execute("""SELECT f.*,o.eligible_at,o.expires_at,o.quantity ordered,
      o.symbol asset,o.side direction,q.recorded_at,q.event_time,q.received_at receipt,
      q.bid,q.ask,q.venue,q.sequence,q.order_id proof_order
      FROM paper_fills f LEFT JOIN paper_orders o ON o.id=f.order_id
      LEFT JOIN study_quotes q ON q.fill_id=f.id ORDER BY f.id""")
    for r in records:
        count += 1
        s,q,p = r["symbol"],r["quantity"],r["price"]
        buy = r["side"]=="BUY"
        if (s!=r["asset"] or r["side"]!=r["direction"] or q<=0 or p<=0
                or r["side"] not in ("BUY","SELL")):
            raise ValueError("Invalid fill")
        filled[r["order_id"]] += q
        raw = Decimal(q)*p/SCALE
        notional = round(raw)
        fee = int((raw*rate).to_integral_value(rounding=ROUND_CEILING))
        if fee!=r["fee"]:
            issues["fee"] += 1
        if (r["venue"]!="Binance Spot" or r["proof_order"]!=r["order_id"] or
                r["time"]!=r["event_time"] or r["receipt"]!=r["received_at"] or
                r["quote_id"]!=f'Binance:{r["event_time"]}:{r["sequence"]}' or
                not 0<=r["recorded_at"]-r["receipt"]<=5000 or r["receipt"]<r["eligible_at"]
                or (r["expires_at"] is not None and r["recorded_at"]>r["expires_at"])):
            issues["proof"] += 1
        else:
            bid,ask = Decimal(r["bid"]),Decimal(r["ask"])
            diff = (p-ask*SCALE) if buy else (bid*SCALE-p)
            if not 0<bid<ask or diff<0 or round(diff*q/SCALE)!=r["friction"]:
                issues["friction"] += 1
        fees += fee
        friction += r["friction"]
        held,cost,paid = positions.get(s,(0,0,0))
        if buy:
            cash -= notional+fee
            positions[s] = (held+q,cost+notional,paid+fee)
            if r["pnl"] is not None:
                issues["pnl"] += 1
        else:
            if q>held:
                raise ValueError("Sale exceeds position")
            basis = cost*q//held
            entry_fee = paid*q//held
            cash += notional-fee
            gain = notional-fee-basis-entry_fee
            realized += gain
            if gain!=r["pnl"]:
                issues["pnl"] += 1
            if held==q:
                del positions[s]
            else:
                positions[s] = (held-q,cost-basis,paid-entry_fee)
        if cash<0:
            issues["cash"] += 1
    for order in db.execute("SELECT id,quantity,remaining FROM paper_orders"):
        if order["quantity"]-order["remaining"]!=filled[order["id"]]:
            issues["quantity"] += 1
    actual = {r[0]:tuple(r[1:]) for r in db.execute(
        "SELECT symbol,quantity,cost,entry_fee FROM paper_positions")}
    if positions!=actual:
        issues["positions"] += 1
    delta = cash-db.execute("SELECT cash FROM paper_accounts WHERE currency='USDT'").fetchone()[0]
    if delta:
        issues["cash"] += 1
    return dict(fills=count,fees=fees/SCALE,friction=friction/SCALE,realized=realized/SCALE,
                delta=delta/SCALE,issues=dict(issues),ok=not issues)


def accounts():
    result = []
    for group,folder,names in (("15","phase15.sqlite3.phase15",("active","passive")),
                               ("16","phase16","ABCDEF"),("League","phase15.sqlite3.league","ABCDEFGH"),
                               ("Shadow","strategy-forward",ROLES)):
        for name in names:
            try:
                with closing(open_readonly(DATA/folder/(name+".sqlite3"))) as db:
                    record = reconcile(db)
            except (sqlite3.Error,ValueError,KeyError,TypeError,ArithmeticError):
                record = dict(ok=False,issues={"unavailable":1})
            result.append(dict(name=f"{group} · {name}",**record))
    return result
