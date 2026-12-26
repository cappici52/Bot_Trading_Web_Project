import sqlite3
from server.lab30 import init,DAY,accounts,CAPITAL
from server.stats30 import stats,checkpoints
import json


def test_gaps_and_cutoff():
    db = sqlite3.connect(":memory:")
    init(db,0)
    assert checkpoints(db,DAY)=={}
    assert not stats(db,DAY)["curve"]
    for t,v in [(0,12500),(DAY,9000),(7*DAY,15000)]:
        db.execute("insert into marks values(?,?,?,?,?)",(t//60000,t,1,2,json.dumps(dict.fromkeys(accounts(db),v))))
    result = checkpoints(db,7*DAY)[7]
    assert result["last"]==DAY and result["coverage"]<.01
    assert result["rows"]["strict.hold"]["net"]==9000-CAPITAL
    assert round(result["rows"]["strict.hold"]["dd"],3)==.28
    assert checkpoints(db,91*DAY)[7]==result
    assert len(checkpoints(db,91*DAY))==4
    db.close()
