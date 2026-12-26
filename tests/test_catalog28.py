from server.catalog28 import unpack,persist,collect


def test_units_and_isolation(tmp_path):
    x = list(unpack(10,dict(rows={"test":dict(normal=dict(net=-2,worst=3,closed=4))})))[0]
    assert x["net"]==-.02 and x["dd"]==.03
    path = tmp_path/"index.sqlite"
    assert len(persist([dict(phase=10,source="test",**x)],path))==1
    assert persist([],path)==[]
    assert collect(tmp_path)[0]==[]
    assert not (tmp_path/"paper.sqlite3").exists()
