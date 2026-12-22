import numpy as np
import pandas as pd
from server.gate20 import select


def test_skip_before_position_lock_and_reject_missing():
    events = pd.DataFrame(dict(at=[1,2,3,4,5],exit=[3,3,4,4,5],symbol=["X"]*5))
    p = dict(stress=np.array([-1,.001,.004,0,np.nan]))
    assert select(events,p)["at"].tolist()==[2]
