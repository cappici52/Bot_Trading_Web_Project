import numpy as np
from .horizon_models import features


def context(bars,style):
    # Only complete higher buckets are available at the decision close.
    step = style.step
    x = features(bars,bars,style)
    c = bars.close
    ready = x.notna().all(axis=1)&(np.arange(len(x))>=40*style.factor)
    x["market"] = ready&(x.trend>0)
    x["confirm"] = (c>bars.open)&(x.volume>=.8)&(x.r3>0)
    x["base"] = x.market&(x.ema>0)&x.rsi.between(.45,.75)&(x.r3>0)&(x.volume>=.8)
    x["sell"] = (x.ema<0)&(x.r3<0)
    return x


def segments(bars,style):
    if not bars.index.is_monotonic_increasing or bars.index.has_duplicates:
        raise ValueError("Invalid time order")
    return bars.groupby(bars.index.to_series().diff().ne(style.step).cumsum())
