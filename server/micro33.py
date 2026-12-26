"""Read-only Phase 33 screen. No quotes from this module are execution eligible."""
from contextlib import closing
from decimal import Decimal
import json
import math
from statistics import median

from .edge_history import ROOT, open_readonly
from .horizons import SYMBOLS, MINUTE, DAY

DATA = ROOT.parent
SPAN = 7*DAY


def snapshot(raw):
    data = json.loads(raw)
    seq = data["lastUpdateId"]
    if type(seq)!=int or seq<=0:
        raise ValueError("Missing sequence")
    sides = []
    for name,direction in (("asks",1),("bids",-1)):
        side = [(Decimal(p),Decimal(v)) for p,v in data[name]]
        if (len(side)!=10 or not all(math.isfinite(n) and n>0 for pair in side for n in pair)
                or any(direction*(b[0]-a[0])<=0 for a,b in zip(side,side[1:]))):
            raise ValueError("Invalid depth")
        sides.append(side)
    ask,bid = (s[0][0] for s in sides)
    if ask<=bid:
        raise ValueError("Crossed depth")
    sell,buy = [sum(p*q for p,q in side) for side in sides]
    return dict(seq=seq,sides=sides,mid=(ask+bid)/2,book=float((buy-sell)/(buy+sell)),
                spread=float(20000*(ask-bid)/(ask+bid)))


def pressure(db,s,at):
    # Require a corresponding on-time Binance 1m close, excluding archive backfills.
    rows = db.execute("""SELECT p.minute,p.buy,p.sell,c.received_at FROM pressure p
        JOIN market_candles c ON c.symbol=p.symbol AND c.time=p.minute
        WHERE p.symbol=? AND p.minute BETWEEN ? AND ? AND c.source='Binance'
        AND c.venue='Binance Spot' AND c.currency='USDT' AND c.timeframe='1m' AND c.closed=1""",
        (s,at-SPAN-2*MINUTE,at-MINUTE))
    result = {}
    for t,b,a,received in rows:
        if (t%MINUTE==0 and 57000<=received-t<=65000 and math.isfinite(a+b)
                and min(a,b)>=0 and a+b>0):
            result[t] = (b-a)/(a+b)
    return result


def align(rows,flow):
    samples = []
    invalid = gaps = 0
    last = 0
    for t,raw in rows:
        try:
            row = snapshot(raw)
            if row["seq"]<=last:
                raise ValueError("Stale sequence")
        except (ValueError,KeyError,TypeError,ArithmeticError):
            invalid += 1
            continue
        last = row["seq"]
        # Five seconds grace for close publication. Never forward-fill missing pressure.
        minute = (t-5000)//MINUTE*MINUTE-MINUTE
        if samples and not 55000<=t-samples[-1]["at"]<=65000:
            gaps += 1
        samples.append(dict(row,at=t,flow=flow.get(minute),segment=gaps))
    return samples,invalid,gaps


def inputs(base,s,at):
    with closing(open_readonly(base/"phase18"/"forward"/"feed.sqlite3")) as db:
        flow = pressure(db,s,at)
    with closing(open_readonly(base/"phase24"/"depth.sqlite")) as db:
        rows = db.execute("SELECT at,levels FROM samples WHERE at BETWEEN ? AND ? AND s=? ORDER BY at",
                          (at-SPAN,at,s))
        return align(rows,flow)


def latency(base,s,at,size):
    with closing(open_readonly(base/"phase20"/"observations.sqlite3")) as db:
        rows = db.execute("""SELECT roundTrip,arrival FROM probes WHERE symbol=? AND size=?
                AND at BETWEEN ? AND ? AND roundTrip IS NOT NULL AND arrival IS NOT NULL""",
                          (s,size,at-SPAN,at-30000)).fetchall()
    if not rows:
        return None
    return dict(n=len(rows),book=median(x[0] for x in rows),arrival=median(x[1] for x in rows))
