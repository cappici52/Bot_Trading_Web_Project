import numpy as np
import pandas as pd
import pytest

from server.phase108 import CAPITAL, evaluate, DAY, M
from server.phase110 import match, paired, record


def test_actual_sizing_and_skipped_overlap_reconcile():
    row = dict(symbol="X", start=0, end=M, entry=100, stop=95, rank=2,
               market="range", reason="target", marks=np.array([110.]),
               gross=.10, net=.096)
    book = {}
    matrix = pd.DataFrame({"X": {"X": 1.}})
    result, _ = evaluate([row, row], lambda _: matrix, 0, DAY,
                         on_fill=lambda *args: record(book, *args))
    assert len(book) == result["n"] == 1
    fill = book["X", 0]
    assert fill["net"] == pytest.approx(result["net"] * CAPITAL)
    assert fill["cost"] == pytest.approx(fill["units"] * .4)
    assert fill["exit"] == pytest.approx(110)
    with pytest.raises(ValueError, match="Duplicate"):
        record(book, row, 1, 1)


def test_pairing_preserves_both_sizes_and_unmatched_trades():
    def fill(rank, net):
        return dict(rank=rank, net=net, units=abs(net), cost=.1)
    a = {("A", 0): fill(1, 10), ("A", 1): fill(2, -4)}
    b = {("A", 0): fill(1, 7), ("B", 0): fill(5, -6), ("B", 1): fill(3, 1)}
    rows = match(a, b)
    assert [r["group"] for r in rows] == ["shared", "added", "only3", "only5"]
    assert sum(r["net5"] - r["net3"] for r in rows) == -4
    assert rows[1]["cost3"] == rows[2]["cost5"] == 0


def test_paired_calendar_sampling_and_sign():
    a = np.linspace(-.03, .03, 48)
    assert paired(a, a) == [0, 0, 0]
    assert paired(a, a + .001, 30)[0] > 0
    with pytest.raises(ValueError):
        paired(a, a[:-1])
