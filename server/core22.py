import pandas as pd
from .audit22 import HOUR,STEP
from .scenarios20 import after,SCENARIOS


def holdings(symbol,bars,states=None):
    rows = []
    start = None
    def close(end,price,reason):
        gross = price/bars.at[start,"open"]-1
        rows.append(dict(symbol=symbol,at=start,exit=end,gross=gross,reason=reason,
                         net=after(gross,*SCENARIOS["base"]),stress=after(gross,*SCENARIOS["stress"])))
    if states is None:
        start = bars.index[0]
    else:
        previous = None
        for t in bars.index:
            gap = previous is not None and t!=previous+STEP
            previous = t
            if not gap and t%HOUR:
                continue
            up = not gap and states.state.get(t)=="up"
            if start is not None and not up:
                close(t,bars.at[t,"open"],"gap" if gap else "regime")
                start = None
            elif start is None and up:
                start = t
    if start is not None:
        close(bars.index[-1],bars.close.iloc[-1],"end")
    return pd.DataFrame(rows,columns=["symbol","at","exit","gross","reason","net","stress"])
