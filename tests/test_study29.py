from server.study29 import qualified,CHECKS,PANELS


def test_all_required():
    panels = {k:{"rows":{"vote":{"checks":dict.fromkeys(CHECKS,True)}}} for k in PANELS}
    assert qualified(panels)==["vote"]
    panels["future"]["rows"]["vote"]["checks"]["interval"]=False
    assert qualified(panels)==[]
    del panels["future"]
    assert qualified(panels)==[]
