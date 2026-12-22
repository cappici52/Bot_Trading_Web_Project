"""Displayed-book impact only. No order routing or extrapolation."""
from decimal import Decimal
from heapq import nlargest,nsmallest

from .league import eligible, SOURCE, SYMBOLS

SIZES = (100,1000,10000)


def levels(engine,book,q,at):
    if (q.symbol not in SYMBOLS or not eligible(q,q.symbol,at) or engine.feeds.get(SOURCE)!="Connected"
            or engine.quote(q.symbol,at)!=q or q.sequence!=book.sequence or not engine.liquidity(q,at)):
        return None
    bids = nlargest(10,(p for p in book.bids if p>=book.floor))
    asks = nsmallest(10,(p for p in book.asks if p<=book.ceiling))
    if len(bids)<10 or len(asks)<10 or bids[0]!=q.bid or asks[0]!=q.ask:
        return None
    return ([(p,book.asks[p]) for p in asks],[(p,book.bids[p]) for p in bids])


def walk(side,qty):
    if not side or qty<=0:
        return None
    left,total = qty,Decimal(0)
    for price,available in side:
        used = min(left,available)
        total += price*used
        left -= used
        if not left:
            return total/qty
    return None


def impact(pair,qty):
    buy,sell = [walk(side,qty) for side in pair]
    if buy is None or sell is None:
        return None
    return dict(buy=float((buy/pair[0][0][0]-1)*10000),
                sell=float((1-sell/pair[1][0][0])*10000),
                spread=float(20000*(pair[0][0][0]-pair[1][0][0])/(pair[0][0][0]+pair[1][0][0])),
                roundTrip=float((buy/sell-1)*10000))
