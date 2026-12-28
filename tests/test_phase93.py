from copy import deepcopy

import pytest

from server.phase93 import MINUTE as M, audit, compare, stats
from server.planner35 import levels

P = dict(**levels(100,2),created=10,expires=4*M,style="day",state="range",score=90,action="HOLD")


def test_same_minute_stop_first_and_no_lookahead():
    bars = {0:(100,120,90,95),M:(100,111,95,100)}
    assert compare(P,bars,2*M-1)==("pending",[])
    outcome,rows = compare(P,bars,2*M)
    assert outcome=="matched"
    assert all(r["ambiguous"] and r["stress"]<r["net"]<r["gross"]<0 for r in rows)
    assert compare(P,{**bars,2*M:(105,120,99,115)},3*M)==(outcome,rows)


def test_trail_only_applies_next_minute_and_fixed_targets_do_not_trail():
    bars = {M:(100,104,98,102),2*M:(100,110,99,109)}
    orig = deepcopy(P)
    _,rows = compare(P,bars,3*M)
    assert [r["gross"] for r in rows[:4]]==pytest.approx([P["units"]*n for n in (3,6,9,0)])
    assert rows[3]["net"]<0 and P==orig
    assert rows[:4]==rows[4:]


def test_gap_excludes_every_method_even_if_tp1_was_reached():
    assert compare(P,{M:(100,104,99,102),3*M:(102,110,100,108)},4*M)==("gap",[])
    assert compare(P,{M:(98,95,97,99)},3*M)==("gap",[])


def test_skipped_slots_and_groups_do_not_mix_with_live_outcomes():
    bars = {M:(101,110,99,106)}
    rows = [dict(plan=P,symbol="BTC",progress={"pnl":999999},state="CLOSED"),
            dict(plan=dict(P,action="WAIT_CONFIRM",score=70),symbol="ETH")]
    groups = audit(2*M,rows,{"BTC":bars})["groups"]
    assert groups["WAIT_CONFIRM"]["counts"]=={"gap":1}
    g = groups["HOLD"]
    assert g["counts"]=={"matched":1}
    assert g["methods"][0]["summary"]==stats([None])
    n = g["methods"][4]["cuts"]["score"]["90–100"]
    assert n["plans"]==n["closed"]==n["wins"]==1
    assert 0<n["net"]<n["gross"]<P["units"]*2
    assert n["pf"] is None
    assert stats([])["mean"] is None


def test_expiry_and_no_chasing_above_tp1():
    assert compare(dict(P,expires=M),{},M)==("expired",[])
    assert compare(P,{M:(104,110,102,105)},2*M)==("matched",[None]*8)
    assert audit(0,[],{})["start"] is None
