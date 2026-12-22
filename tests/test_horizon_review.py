from contextlib import ExitStack,closing
import json

from server.horizons import Accounts, DAY, STYLES
from server.horizon_review import checkpoints, monitor_models
from server.horizon_history import archive


def test_checkpoint_stays_frozen(tmp_path):
    with ExitStack() as stack:
        desk = Accounts(tmp_path,stack)
        with desk.db:
            desk.db.execute("INSERT INTO trial VALUES(1,?)",(DAY,))
            desk.db.execute("INSERT INTO marks VALUES(?,?,?,?)",(8*1440,"A",8*DAY,9999))
        checks = checkpoints(tmp_path)
        assert checks["A"]["D7"]["net"]==-1
        assert "D14" not in checks["A"] and not checks["F"]
        with desk.db:
            desk.db.execute("UPDATE marks SET equity=10001")
        assert checks==checkpoints(tmp_path)


def test_shadow_waits_for_next_open_and_mature_labels(tmp_path,monkeypatch):
    from server import horizon_review as hr
    style = STYLES["A"]
    folder = tmp_path/"A"
    folder.mkdir()
    model = dict(report=dict(end=DAY,version=1,family="logistic"),model={})
    (folder/"123.json").write_text(json.dumps(model))
    import numpy as np
    monkeypatch.setattr(hr,"predict",lambda *args:(np.array([.1,.2,.3]),np.array([0.])))
    end = 2*DAY
    monkeypatch.setattr(hr,"now_ms",lambda:end+10)
    snap = {"A":dict(end=end,rows={s:dict(inputs=[1]) for s in hr.SYMBOLS})}
    assert monitor_models(tmp_path,snap)["A"][0]["observations"]==0
    with closing(archive(tmp_path)) as db:
        with db:
            db.executemany("INSERT INTO bars VALUES(?,?,?,?,?,?,?,?)",[(s,"1m",end+i*style.step,1,1,1,1,1)
                           for s in hr.SYMBOLS for i in range(style.bars+2)])
    snap["A"]["end"] = end+(style.bars+1)*style.step
    assert monitor_models(tmp_path,snap)["A"][0]["observations"]==0
    snap["A"]["end"] += style.step
    assert monitor_models(tmp_path,snap)["A"][0]["observations"]==3
