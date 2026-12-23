import pandas as pd
from server.ensemble26 import training
from server.panel26 import NEW,DEV


def test_purged_and_blind():
    x = pd.DataFrame(dict(s=[DEV[0],NEW[0],DEV[1]],end=[1,1,2]))
    assert training(x,2).index.tolist()==[0]
