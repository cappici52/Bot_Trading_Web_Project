"""Historical attribution for two fixed Phase 109 portfolios. No model selection."""
import json
import math

import numpy as np

from .meta_history import atomic, execution_lock
from .phase108 import CAPITAL, evaluate
from .phase109 import DEV, FIRST, END, PLAN, PUBLIC, ROOT, inputs, select


def paired(a, b, block=7):
    """Resample the same contiguous calendar blocks for both portfolios."""
    if len(a) != len(b) or len(a) < block or block < 1:
        raise ValueError("Expected aligned daily returns")
    rng = np.random.default_rng(110)
    windows = np.lib.stride_tricks.sliding_window_view(np.column_stack((a, b)), block, axis=0)
    gaps = []
    for _ in range(20):
        indices = rng.integers(len(windows), size=(100, math.ceil(len(a) / block)))
        sample = windows[indices].transpose(0, 2, 1, 3).reshape(100, 2, -1)
        nav = np.prod(1 + sample[:, :, :len(a)], axis=2)
        gaps.extend(nav[:, 1] - nav[:, 0])
    return np.quantile(gaps, [.025, .5, .975]).tolist()


def record(book, row, units, pnl):
    key = row["symbol"], row["start"]
    if key in book:
        raise ValueError("Duplicate fill")
    gross = units * row["entry"] * row["gross"]
    book[key] = dict(symbol=key[0], start=key[1], end=row["end"], rank=row["rank"],
                     market=row["market"], reason=row["reason"], entry=row["entry"],
                     exit=row["entry"] * (1 + row["gross"]), units=float(units),
                     cost=float(gross - pnl), net=float(pnl))


def match(a, b):
    trades = []
    for key in sorted(a.keys() | b.keys(), key=lambda k: (k[1], k[0])):
        x, y = a.get(key), b.get(key)
        trade = y or x
        group = ("shared" if x and y else "only3" if x else
                 "added" if trade["rank"] > 3 else "only5")
        info = {k: v for k, v in trade.items() if k not in ("units", "cost", "net")}
        for suffix, fill in (("3", x), ("5", y)):
            for field in ("units", "cost", "net"):
                info[field + suffix] = fill[field] if fill else 0
        trades.append(dict(info, group=group))
    return trades


def study():
    original = json.loads((ROOT / "report.json").read_text(encoding="utf-8"))
    if original["plan"] != PLAN or original["version"] != 1:
        raise ValueError("Phase 109 protocol mismatch")
    _, rows, corr = inputs(DEV)
    books, daily = [], []
    for n in (3, 5):
        book = {}
        sample = select(rows, n, FIRST, END)
        stats, returns = evaluate(sample, corr, FIRST, END,
                                  on_fill=lambda *args: record(book, *args))
        ref = next(r for r in original["base"]["results"] if r["size"] == n)
        net = math.fsum(t["net"] for t in book.values())
        if (len(book) != ref["n"] or len(sample) != ref["signals"]
                or not math.isclose(net, ref["net"] * CAPITAL, abs_tol=1e-6)
                or not math.isclose(net, stats["net"] * CAPITAL, abs_tol=1e-6)):
            raise ValueError("Phase 109 reconciliation failed")
        books.append(book)
        daily.append(returns)
    return dict(version=1, capital=CAPITAL, source=original["at"], trades=match(*books),
                intervals={str(k): paired(*daily, k) for k in (7, 30)})


if __name__ == "__main__":
    with execution_lock(ROOT / "research"):
        report = study()
        atomic(PUBLIC.with_name("study110.json"), report)
        print(report["intervals"])
