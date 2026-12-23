import pandas as pd
from server.cooldown21 import fresh,unlocked


def test_no_late_entry_or_early_unlock():
    x = pd.Series([True,True,False,True,True],index=[0,1,2,3,5])
    assert fresh(x,1).tolist()==[True,False,False,True,True]
    assert not unlocked(130,105,10)
    assert unlocked(140,105,10) and unlocked(110,105,10,0)
