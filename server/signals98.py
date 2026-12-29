"""Closed-candle inputs only. No candle is an execution price."""
import numpy as np
import pandas as pd

from .entries87 import accepts
from .frames75 import policy, reason, trend
from .market_data.binance import SOURCE
from .phase74 import classify
from .planner35 import DAY, HOUR, MINUTE, closed, context
from .replay86 import STEP, candidate

BTC = "BTCUSDT"


def bars(book,s,frame,cut,n):
    step = {"1m":MINUTE,"1h":HOUR,"4h":4*HOUR,"1d":DAY}[frame]
    end = cut//step*step
    return closed(book.market_bars(SOURCE,s,frame,n,before=end),end,step,n)


def state(hourly):
    prices = np.array([x.close for x in hourly[-25:]])
    return classify(prices[-1]/prices[0]-1,np.std(np.diff(prices)/prices[:-1],ddof=1))


def swing(book,s,cut):
    hour = bars(book,s,"1h",cut,25)
    btc = bars(book,BTC,"1h",cut,25)
    daily = bars(book,BTC,"1d",cut,40)
    week,day = trend(pd.Series({v.time:v.close for v in daily}),cut)
    recent = bars(book,s,"1m",cut,15)
    high,low = max(b.high for b in recent),min(b.low for b in recent)
    peak = max(b.high for b in bars(book,s,"4h",cut,6))
    close = hour[-1].close
    previous = np.array([b.close for b in hour[:-1]])
    median = np.median([b.volume for b in hour[:-1]])
    if median<=0 or close!=recent[-1].close:
        raise ValueError("Inconsistent market history")
    info = dict(week=week,day=day,state=state(btc),dip=(peak-close)/peak,
                hour=close/previous[-1]-1,volume=hour[-1].volume/median,
                position=(close-low)/(high-low) if high>low else None)
    signal = bool(close/previous[0]-1>.01 and info["hour"]<=-.003 and
                  close>previous.mean() and info["volume"]>=1.5)
    return signal,info,policy(info,"full"),reason(info)


def scan(book,s,cut):
    raw = {k:bars(book,s,k,cut,250 if k=="1m" else 80) for k in ("1m","1h","4h","1d")}
    btc = bars(book,BTC,"1h",cut,49)
    info = context(raw,btc,cut)
    p = dict(candidate(info,cut),atr=info["atr"])
    a = raw["1h"]
    p["stronger"] = bool(a[-1].close/a[-25].close>btc[-1].close/btc[-25].close)
    p["market"] = state(btc)
    return p


def allowed(plan,ask):
    return bool(accepts("cost",plan,None,ask,None))
