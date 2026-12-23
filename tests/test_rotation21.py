import pandas as pd
from server.rotation21 import rotate


def test_cash_on_tie_gap_or_negative():
    tables = {s:pd.DataFrame(dict(r24=v,market=True)) for s,v in
              zip("AB",([1,1,1,-1,1,1],[0,0,1,-2,None,2]))}
    rotate(tables)
    assert tables["A"].rotate.tolist()==[True,False,False,False,False,False]
    assert tables["B"].rotate.tolist()==[False]*5+[True]
    assert tables["A"].leave.iloc[2]
