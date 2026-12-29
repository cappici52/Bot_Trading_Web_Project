from types import SimpleNamespace

import pandas as pd
import pytest

from server.archive101 import EXTRA, MONTHS, PLAN, location
from server.live101 import ExtraFeed, Observer
from server.market_data.binance import BinanceSession, SYMBOLS
from server.market_data.types import Quote
from server.models import ASSETS
from server.phase101 import M, DAY, segments


def test_research_symbols_do_not_expand_execution_or_old_studies():
    assert not set(EXTRA).intersection(ASSETS)
    assert SYMBOLS==("BTCUSDT","ETHUSDT","SOLUSDT")
    assert Observer.symbols==tuple(EXTRA)
    assert BinanceSession(SimpleNamespace()).symbols==SYMBOLS
    assert sum(map(len,PLAN["frames"].values()))*len(PLAN["ticks"])==PLAN["family"]
    with pytest.raises(ValueError):
        location("BNBUSDT",MONTHS[-1]+pd.DateOffset(months=1))


def test_extra_quotes_require_live_session_and_eligible_timestamp():
    feed=ExtraFeed(SimpleNamespace(halted=False,production=True),None)
    assert BinanceSession(feed).symbols==tuple(EXTRA)
    feed.status("Binance","Connected")
    q=Quote("XRPUSDT","Binance","Binance Spot","USDT",10000,10000,1,1.1,500,1.2,500)
    feed.on_quote(q)
    assert not feed.quote(q.symbol,10000)
    feed.session_guards["Binance"]=lambda s,at:"OPEN"
    assert feed.quote(q.symbol,10001)==q
    assert not feed.quote(q.symbol,9999)
    assert not feed.quote(q.symbol,15001)
    feed.status("Binance","Recovering")
    assert all(x["quote"] is None and x["price"] is None for x in feed.assets(10002))


def test_incomplete_utc_day_breaks_replay():
    frame=pd.DataFrame(index=pd.RangeIndex(0,4*DAY,M)).drop(DAY+M)
    assert list(segments(frame))==[(0,DAY),(2*DAY,4*DAY)]
