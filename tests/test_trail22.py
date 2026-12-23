import pandas as pd
from server.trail22 import follow,STEP


def test_next_candle_ratchet_and_gap_down():
    bars = pd.DataFrame(dict(open=[100,105,102],high=[106,105,104],low=[99,104,101]),index=[0,STEP,2*STEP])
    state = pd.DataFrame(dict(atr=[.5]))
    assert follow(bars,0,2,state)==(STEP,104.5,"trail")
    bars.loc[STEP,"open"]=103
    bars.loc[STEP,"low"]=102
    assert follow(bars,0,2,state)==(STEP,103,"trail")
