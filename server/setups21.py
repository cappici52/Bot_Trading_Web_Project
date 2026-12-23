import pandas as pd
from .context21 import segments,context
from .cooldown21 import fresh


def triggers(b,x,step):
    c = b.close
    ema = c.ewm(span=20,adjust=False).mean()
    recovery = (c>ema)&(c.shift()<=ema.shift())
    prior = b.high.shift().rolling(20).max()
    broken = prior.where(c>prior).shift().ffill(limit=3)
    touch = (b.low<=broken)&(c>broken)
    touched = (b.low<=broken).groupby((c>prior).shift(fill_value=False).cumsum()).cumsum()
    ready = x.market&x.confirm
    edge = fresh(x.base,step)
    return x.assign(first=edge,cool=edge,pullback=ready&recovery,
                    retest=ready&touch&(touched==1))


def signals(bars,style):
    parts = [triggers(b,context(b,style),style.step) for _,b in segments(bars,style)
             if len(b)>=40*style.factor+1]
    return pd.concat(parts).reindex(bars.index) if parts else pd.DataFrame(index=bars.index,
        columns=["base","first","cool","pullback","retest","sell","r24","market"])
