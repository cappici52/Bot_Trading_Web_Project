import pandas as pd
from server.timing21 import annotate,audit


def test_age_is_per_symbol_gap_resets():
    t = pd.DataFrame(dict(at=[1,1,2,3,5],exit=[1,2,2,3,5],symbol=list("ABABA"),
                          baseline=1,net=.01,stress=0.))
    assert annotate(t,1).age.tolist()==[0,0,1,0,0]
    x = audit(t,1)
    assert x["late"]["n"]==1 and x["immediate"]["n"]==2
