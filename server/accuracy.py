"""Uncapped prospective results. One immutable forecast per zone and anchor."""
from collections import Counter, defaultdict
from contextlib import closing
import sqlite3

import numpy as np


def interval(closed):
    # Resample UTC entry days together so overlapping setups are not treated as independent.
    days = defaultdict(list)
    for row in closed:
        days[row["opened"] // 86_400_000].append(row["pnl"])
    if len(closed) < 30 or len(days) < 10:
        return None
    totals = np.array([(sum(v), len(v)) for v in days.values()])
    rng = np.random.default_rng(42)
    samples = []
    for _ in range(20):
        draws = rng.integers(len(days), size=(100, len(days)))
        pnl, count = totals[draws].sum(axis=1).T
        samples.extend(pnl / count)
    return np.percentile(samples, [2.5, 97.5]).tolist()


def stats(rows):
    closed = [r for r in rows if r["status"] == "CLOSED" and r["pnl"] is not None]
    values = [r["pnl"] for r in closed]
    wins = [v for v in values if v > 0]
    losses = [v for v in values if v < 0]
    decided = len(wins) + len(losses)
    return dict(plans=len(rows), closed=len(values), wins=len(wins), losses=len(losses),
                rate=100 * len(wins) / decided if decided else None,
                net=sum(values) if values else None, mean=sum(values)/len(values) if values else None,
                factor=sum(wins)/-sum(losses) if losses else None, ci=interval(closed),
                exits=dict(Counter(r["exit_reason"] for r in closed)))


def report(path, symbol="All", frame="All", side="All"):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("""
            SELECT o.status,o.reason,o.exit_reason,o.opened,o.pnl,f.score,g.detail
            FROM setup_observations o LEFT JOIN setup_forecasts f USING(id)
            LEFT JOIN setup_gaps g USING(id)
            WHERE (?='All' OR symbol=?) AND (?='All' OR frame=?) AND (?='All' OR side=?)
            ORDER BY o.id
        """, (symbol, symbol, frame, frame, side, side)).fetchall()
    scored = [r for r in rows if r["score"] is not None]
    bands = [{"low": low, "high": high, **stats([r for r in scored if low <= r["score"] <= high])}
             for low, high in [(90, 100), (80, 89), (70, 79), (0, 69)]]
    return dict(summary=stats(scored), bands=bands, legacy=len(rows)-len(scored),
                states=dict(Counter(r["status"] for r in scored)),
                gaps=dict(Counter(r["detail"] or "Unknown" for r in scored if r["reason"] == "Feed gap")))
