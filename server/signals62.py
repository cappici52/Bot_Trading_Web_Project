"""Closed-bar observations from the local production candle store, read-only."""
from contextlib import closing
import math
import pandas as pd

from .strategy_forward import open_readonly
from .research62 import ROOT, SYMBOLS, FRAMES, TICKS, MINUTE, reversal
from .replay61 import bars, levels

SOURCE_DB = ROOT.parent/"phase15.sqlite3"


def read(db, symbol, frame, end, at, limit):
    width = FRAMES.get(frame,1)*MINUTE
    rows = db.execute("""SELECT time,open,high,low,close FROM market_candles
        WHERE source='Binance' AND venue='Binance Spot' AND currency='USDT' AND closed=1
        AND timeframe=? AND symbol=? AND received_at<=? AND time<=?
        ORDER BY time DESC LIMIT ?""",(frame,symbol,at,end-width,limit))
    valid = []
    for i,(t,o,h,l,c) in enumerate(rows):
        if t!=end-(i+1)*width or not (0<l<=o<=h<math.inf and l<=c<=h):
            break
        valid.append((t,o,h,l,c))
    return pd.DataFrame(valid[::-1],columns=["t","open","high","low","close"]).set_index("t")


def engulf(b, minutes, start, end, step, tick):
    # The creation candle and expiry candle cannot confirm a trade.
    if end-start<2*step or minutes.empty or minutes.index[0]>start:
        return []
    path = minutes.loc[start:end-1]
    if len(path)!=(end-start)//MINUTE:
        return []
    prev, last = bars(path.iloc[-2*(step//MINUTE):],step//MINUTE).iloc[-2:].itertuples(index=False)
    sign = 1 if last.close>last.open else -1
    if (sign*(last.close-last.open)<=0 or sign*(prev.close-prev.open)>=0
            or sign*(last.close-prev.open)<0 or sign*(last.open-prev.close)>0):
        return []
    risk = max(tick,math.floor(b.atr/tick+.5)*tick)
    edge = b.bottom if sign==1 else b.top
    out = []
    for zone in (1,2):
        level = math.floor((edge+sign*max(tick,b.atr/2)*(zone==1))/tick+.5)*tick
        extreme = path.low.min() if sign==1 else path.high.max()
        if (sign*(extreme-level)>-risk and level>2*risk and sign*((b.top+b.bottom)/2-level)>0
                and sign*(last.close-level)>=0 and last.low<=level+.25*risk and last.high>=level-.25*risk):
            out.append(("original",sign,zone,level,risk))
    return out


def scan(at, path=SOURCE_DB):
    end = at//MINUTE*MINUTE
    data = {}
    with closing(open_readonly(path)) as db:
        for symbol in SYMBOLS:
            minutes = read(db,symbol,"1m",end,at,1500)
            if minutes.empty:
                continue
            output = {}
            for frame,n in FRAMES.items():
                width = n*MINUTE
                anchor = end//width*width
                if n<60:
                    candles = bars(minutes.loc[:anchor-1].tail(1000),n)
                else:
                    candles = read(db,symbol,frame,anchor,at,1000)
                if len(candles)<34 or candles.index[-1]!=anchor-width:
                    continue
                b = levels(candles,1)
                tick = TICKS[symbol]
                decisions = []
                if end==anchor:
                    row = reversal(b,tick).iloc[-1]
                    if row.sign:
                        decisions.append(("mean",int(row.sign),0,float(row.target),float(row.risk)))
                else:
                    step = MINUTE if n==5 else 5*MINUTE
                    if end%step==0:
                        decisions = engulf(b.iloc[-1],minutes,anchor,end,step,tick)
                output[frame]=(anchor,decisions)
            data[symbol]=output
    return end,data
