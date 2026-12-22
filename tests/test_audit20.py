from decimal import Decimal as D
import pandas as pd
import pytest

from server.audit20 import reconcile
from server.engine import Engine
from server.league import HoldLedger, open_book, SOURCE, VENUE
from server.market_data.types import Quote
from server.models import Settings
from server.paper.ledger import amount


def test_double_charge_rejected():
    cfg = Settings()
    t = pd.DataFrame(dict(gross=[0.],net=[-.006]))
    with pytest.raises(ValueError):
        reconcile(t,cfg)


def test_spread_is_in_quotes_and_friction_not_debited_twice(tmp_path):
    with open_book(tmp_path/"test.sqlite3") as book:
        engine = Engine(book,production=True,ledger_class=HoldLedger)
        p = engine.paper
        engine.bot_mode = "RUNNING"
        s = "BTCUSDT"
        engine.status(SOURCE,"Connected")
        engine.sessions[s] = "OPEN"
        engine.instrument_rules[s] = {"LOT_SIZE":{"minQty":".01","maxQty":"10000","stepSize":".01"},
                                      "PRICE_FILTER":{"tickSize":".000001"}}
        def quote(t):
            q = Quote(s,SOURCE,VENUE,"USDT",t,t,t,D("100"),D(500),D("100.01"),D(500))
            engine.on_quote(q,t)
        start = p.account("USDT")["cash"]
        for i,side in enumerate(("BUY","SELL")):
            at = 1700000000000+i*1000
            quote(at)
            p.submit(s,side,"MARKET",D(1),None,side,at,"test")
            quote(at+500)
        rows = p.db.execute("SELECT * FROM paper_fills ORDER BY id").fetchall()
        assert [amount(r["price"]) for r in rows]==[D("100.040003"),D("99.97")]
        buy,sell = rows
        assert p.account("USDT")["cash"]-start==sell["price"]-buy["price"]-sum(r["fee"] for r in rows)
        assert sell["pnl"]==p.account("USDT")["cash"]-start
