import numpy as np
import pandas as pd
from server.arena38 import simulate, paper
from server.contract38 import HOUR


def candles(n):
    return pd.DataFrame(dict(open=100.,low=99.,high=101.,close=100.,volume=1.),
                        index=pd.RangeIndex(0, n*HOUR, HOUR))


def test_stops_before_target_and_fees_once():
    x = candles(2)
    x.loc[0, ["low","high"]] = [90.,110.]
    curve, trades = simulate(x, [1,0], "A")
    assert trades[0]["price"] == 98 and trades[0]["reason"] == "stop"
    assert np.isclose(curve[-1], 2500*.98*.9985/1.0015)
    assert np.isclose(trades[0]["net"], curve[-1]-2500)


def test_exit_after_gap_without_filling_missing_prices():
    x = candles(3).drop(HOUR)
    x.loc[2*HOUR, "open"] = 91.
    curve, trades = simulate(x, [1,1], "A")
    assert len(trades) == 1 and trades[0]["price"] == 91 and trades[0]["reason"] == "gap"
    assert curve[-1] < 2500


def test_paper_future_cannot_change_prefix():
    x = candles(500)
    x.close += np.sin(np.arange(500))
    prior = paper(x.iloc[:400])
    x.iloc[400:] *= 2
    assert prior.equals(paper(x).iloc[:400]) and prior.ne(0).any()


def test_common_budget_and_rank_accounting():
    from server.arena38 import evaluate, TEAMS, SYMBOLS
    x = candles(24*45)
    signals = pd.DataFrame(0, index=x.index, columns=list(TEAMS))
    signals["E"] = 1
    result = evaluate({s:(x,signals) for s in SYMBOLS})
    assert len(result) == 6 and result[-1]["key"] == "E"
    assert result[-1]["count"] == 4 and result[-1]["stress"] < result[-1]["net"]
    for row in result:
        assert np.isclose(row["net"],sum(row["assets"].values()))
        assert np.isclose(row["net"],sum(r["net"] for r in row["diagnostics"]["reasons"].values()))
