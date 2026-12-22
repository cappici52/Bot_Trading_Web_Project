"""Compare a predeclared BTC filter with the same unfiltered opportunities."""
from .hours19 import stats
from .research19 import SYMBOLS, take


def compare(events):
    result = {}
    for s in SYMBOLS[1:]:
        group = events[events.symbol==s]
        result[s] = dict(base=stats(take(group)),positive=stats(take(group,group.btc>0)))
    return result
