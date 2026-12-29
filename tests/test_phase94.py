import json

import pytest

from server.phase94 import build, indexed, rank, tables


def test_floor_excludes_development_and_prevents_cherry_picking():
    t = rank(1,"group",{
        "dev":{"high":{"net":10},"steady":{"net":-1}},
        "first":{"high":{"net":.9},"steady":{"net":.1,"stress":-.01,"dd":-.2},"partial":{"net":10}},
        "second":{"high":{"net":-.1},"steady":{"net":.04,"stress":.02},"partial":{"net":float("nan")}}})
    a,b,c = t["rows"]
    assert a["name"]=="steady" and a["positive"]==2
    assert a["worst"]==.04 and a["stress"]==-.01 and a["values"]["first"]["dd"]==.2
    assert b["name"]=="high" and b["worst"]==-.1 and b["stress"] is None
    assert c["worst"] is None and t["evaluated"]==["first","second"]
    json.dumps(t,allow_nan=False)


def test_zero_fills_are_not_trades_and_cash_is_a_control():
    t = rank(90,"g",{"test":{"cash":{"net":0,"n":0},"skip":{"net":0,"n":0},"trade":{"net":-1,"n":2}}})
    assert [x["worst"] for x in t["rows"]]==[0,-1,None]
    with pytest.raises(ValueError):
        indexed([dict(key="x"),dict(key="x")],"key")


def test_locked_rule_check_cannot_be_applied_to_unchecked_alternatives():
    a = {"periods":{"first":{"scores":{"a":{"net":2},"b":{"net":7}}}},
         "check":{"scores":{"a":{"net":-2}}}}
    dev,locked = tables(89,a)
    assert dev["rows"][0]["name"]=="b"
    assert len(locked["rows"])==1 and locked["rows"][0]["worst"]==-2


def test_offline_audit_does_not_rebuild_missing_reports(tmp_path):
    folder = tmp_path/"web"/"public"
    folder.mkdir(parents=True)
    valid = folder/"study74.json"
    valid.write_text('{"passed":false,"panels":{"test":{"scores":{"a":{"net":0.25}}}}}')
    (folder/"study75.json").write_text("corrupt")
    report = build(tmp_path)
    assert report["issues"][75]=="invalid" and report["issues"][73]=="missing"
    assert report["studies"][0]["failed"] and report["studies"][0]["tables"][0]["unit"]=="%"
    assert len(list(folder.iterdir()))==2 and not (tmp_path/"data").exists()


def test_hypothetical_holds_are_never_pooled_with_queued_plans():
    def group(net):
        return {"methods":[{"mode":"zone","target":1,"summary":{"closed":2,"net":net,"stress":net-2}}]}
    a,b = tables(93,{"groups":{"HOLD":group(-1),"WAIT_CONFIRM":group(3)}})
    assert a["unit"]==b["unit"]=="USDT"
    assert a["rows"][0]["worst"]==-1 and b["rows"][0]["worst"]==3
