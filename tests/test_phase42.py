import pytest
from server.phase42 import qualified, prepare_paper
from server.protocol42 import WINDOWS, RULES, calendar


def panels():
    result = []
    for p in WINDOWS:
        dates,names = calendar(p)
        rows = [dict(key=k,size=s,net=.1,stress=.08,without=.01,dd=.12,bounds=[.02,.03],
                     failures=[] if k=="W2" and s==1 else ["dd"])
                for k in RULES for s in (1.,.5)]
        for r in rows:
            if r["failures"]:
                r["dd"] = .4
        result.append(dict(key=p,start=dates[0],end=dates[-1],names=names,
                           rows=rows,refs=[dict(key=k,net=0.,stress=0.) for k in ("btc","basket")]))
    return result


def test_all_panels_required_and_stopped_paper_only(tmp_path):
    from server.strategy_forward import open_book
    from server.engine import Engine
    data = panels()
    with pytest.raises(ValueError):
        qualified(data[:2])
    assert prepare_paper(data,tmp_path)==["W2-100"]
    assert prepare_paper(data,tmp_path)==["W2-100"]
    with open_book(tmp_path/"W2-100.sqlite3") as book:
        engine = Engine(book,production=True)
        assert engine.halted and not engine.paper.positions() and not engine.paper.open_orders()


def test_denied_or_inconsistent_never_opens(tmp_path):
    data = panels()
    data[-1]["rows"][0]["dd"] = .5
    with pytest.raises(ValueError):
        prepare_paper(data,tmp_path)
    data[-1]["rows"][0]["failures"] = ["dd"]
    assert prepare_paper(data,tmp_path)==[] and not list(tmp_path.iterdir())
