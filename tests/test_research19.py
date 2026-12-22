import sqlite3
import numpy as np
import pandas as pd

from server.research19 import development, LIMIT, opportunities, SYMBOLS, STYLES


def test_development_boundary():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE bars(role,symbol,t,o,h,l,c,v)")
    for t in (LIMIT-4000000,LIMIT-1000000,LIMIT-999999):
        db.execute("INSERT INTO bars VALUES('A',?,?,1,1,1,1,1)",(SYMBOLS[0],t))
    assert list(development(db,"A")[SYMBOLS[0]].index)==[LIMIT-4000000]


def test_proposals_causal():
    i = np.arange(800)
    c = 100+i*.04+np.sin(i*.35)
    bars = pd.DataFrame(dict(open=c,close=c,high=c+.15,low=c-.15,volume=1.),index=i*60000)
    def run():
        return opportunities({s:bars for s in SYMBOLS},"A")
    before = run()
    assert len(before)>0
    bars.iloc[600:] *= 2
    after = run()
    cut = (600-STYLES["A"].bars)*60000
    pd.testing.assert_frame_equal(before[before["at"]<cut],after[after["at"]<cut])
    assert (before.exit>=before["at"]).all()
