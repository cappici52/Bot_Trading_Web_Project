import pandas as pd
from server.lab26 import simulate,CUTS,DAY,promoted,evaluate


def test_joint_monte_carlo():
    x = pd.DataFrame(dict(entry=[CUTS[0]+j*DAY*4 for j in range(230)]*2,
                          net=[.02]*230+[-.02]*230,trough=-.05))
    y = simulate(x,2)
    assert y["p95"]==y["p5"]==0 and y["loss"]==0
    assert promoted({})==[]


def test_empty():
    x = pd.DataFrame(columns=["gross","size","worst","fold","regime","reason","s"],dtype=float)
    x["trend"] = False
    assert not evaluate(x,"trend",40)["passed"]
