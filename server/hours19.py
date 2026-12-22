"""Descriptive Bangkok entry hours. No automatic time filter."""
from .meta_events import take


def stats(t):
    return dict(n=len(t),mean=float(t.net.mean()) if len(t) else None,
                win=float((t.net>0).mean()) if len(t) else None,
                stress=float(t.stress.mean()) if len(t) else None)


def hours(events):
    base = take(events)
    mid = (int(events["at"].min())+int(events["at"].max()))//2
    result = []
    for h in range(24):
        group = base[base.hour==h]
        early,late = group[group.exit<mid],group[group["at"]>=mid]
        state = "thin"
        if min(len(early),len(late))>=30:
            state = ("positive" if min(early.stress.mean(),late.stress.mean())>0 else
                     "negative" if max(early.net.mean(),late.net.mean())<0 else "mixed")
        result.append(dict(hour=h,state=state,**stats(group)))
    return result
