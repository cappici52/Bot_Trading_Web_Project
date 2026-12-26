from server.replay35 import inspect_path,Bar,MINUTE


def test_historical_entry_no_low_fill_or_gap():
    c = dict(close=100.,support=98.,state="up",atr=1.)
    path = [Bar(i*MINUTE,100.,101.,99.,100.,1.) for i in range(180)]
    assert inspect_path(c,path[:-1],0) is None
    assert inspect_path(c,path,0)<0
    path[0] = Bar(0,101.,102.,99.,100.,1.)
    assert inspect_path(c,path,0) is None
    path[0] = Bar(0,100.,105.,97.,100.,1.)
    assert inspect_path(c,path,0)<-.015
