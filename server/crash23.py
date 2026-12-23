from .regime23 import classify


def regime(c):
    signals = classify(c)
    hour = c.pct_change(fill_method=None).median(axis=1)
    day = c.pct_change(24,fill_method=None).median(axis=1)
    alert = (hour<=-.05)|(day<=-.12)
    signals["shock"] = alert
    signals.loc[alert.rolling(24,min_periods=1).max().eq(1),"mode"] = "crash"
    return signals
