import pandas as pd
from server.cross44 import instructions


def test_external_targets_have_no_intermediate_trades_or_final_inventory():
    x = pd.DataFrame({"BTCUSDT":[100,150,110],"B":[10,20,30]},index=[10,20,30])
    events = [dict(at=10,weights={"B":.5},trend=-.1)]
    assert instructions(x,events,"router")=={0:[0,.5],2:[0,0]}
    assert instructions(x,events,"basket")[0]==[.5,.5]
    assert instructions(x,events,"trend")[0]==[0,0]
    assert instructions(x,events,"btc")[0]==[1,0]
