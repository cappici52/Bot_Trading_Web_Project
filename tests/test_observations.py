from decimal import Decimal as D

from server.book import Book
from server.engine import Engine
from server.market_data.binance import SOURCE, VENUE
from server.market_data.types import Quote
from server.models import Bar
from server.observations import FIVE, HOUR, Observations, aggregate, candidates, block_reason
from server.accuracy import report, stats


def test_score_frozen_on_creation_and_quote_gap(tmp_path):
    path = tmp_path / "study.db"
    book = Book(path)
    engine = Engine(book, production=True)
    study = Observations(engine)
    at, symbol = 100*HOUR, "BTCUSDT"
    engine.instrument_rules[symbol] = {"PRICE_FILTER": {"tickSize": ".01"}}
    for frame, width, n in [("1m", 60000, 240), ("1h", HOUR, 20)]:
        engine.candles_closed[symbol, frame] = at-width
        bars = [Bar(at-i*width, 100, 102, 99, 101, 1) for i in range(n, 0, -1)]
        # The unclosed candle must have no influence.
        bars.append(Bar(at, 100, 500, 1, 490, 1))
        book.save_market_bars(SOURCE, VENUE, "USDT", symbol, frame, bars, at)
    q = Quote(symbol, SOURCE, VENUE, "USDT", at, at, 1, D("98.99"), D(100), D(99), D(100))
    study.observe(q, at)
    query = "SELECT score,atr,rsi,bid FROM setup_forecasts JOIN setup_observations USING(id) WHERE side='BUY'"
    assert [tuple(r) for r in book.db.execute(query)] == [(80, 3, 50, 98.99)] * 2
    study.seen.clear()
    study.observe(Quote(symbol, SOURCE, VENUE, "USDT", at+1, at+1, 2, D(100), D(100), D("100.01"), D(100)), at+1)
    assert [tuple(r) for r in book.db.execute(query)] == [(80, 3, 50, 98.99)] * 2
    engine.binance_failure = (at+4000, "Depth sequence gap")
    study.expire_feed(symbol, at+5001)
    assert report(path)["states"] == {"WAIT": 4}
    study.expire_feed(symbol, at+5002)
    result = report(path, symbol, "1h", "BUY")
    assert result["gaps"] == {"Depth sequence gap": 1}
    assert result["bands"][1]["plans"] == 1
    assert result["summary"]["rate"] is None and result["summary"]["net"] is None
    book.db.close()


def test_outcomes_and_cluster_interval():
    rows = [dict(status="CLOSED", opened=i*86400000, pnl=v, exit_reason=k)
            for i in range(10) for v,k in [(3,"TP2"),(-1,"SL"),(0,"BE")]]
    assert stats(rows[:-1])["ci"] is None
    result = stats(rows + [dict(status="CANCELLED", pnl=100)])
    assert result["rate"] == 50 and result["net"] == 20 and result["factor"] == 3
    assert result["ci"] == [2/3, 2/3] and result["exits"]["SL"] == 10
    assert stats([dict(r, opened=1) for r in rows])["ci"] is None


def test_consecutive_bars_only_and_heat():
    bars = [Bar(i*60000, 100, 102, 99, 101, 1) for i in range(20)]
    assert len(aggregate(bars, 5, 4*FIVE)) == 4
    assert len(aggregate(bars[:9]+bars[10:], 5, 4*FIVE)) == 2
    rows = [Bar(i*HOUR, 100, 102, 99, 101, 1) for i in range(20)]
    assert list(candidates(rows, "1h", 20*HOUR, .01))
    assert not list(candidates(rows[:-1], "1h", 20*HOUR, .01))
    held = [{"side":"BUY","budget":150,"protected":0}]
    assert block_reason(held, "SELL", 1) == "No hedge"
    assert block_reason(held, "BUY", 1) == "Directional heat"
    held[0]["protected"] = 1
    assert not block_reason(held, "BUY", 1)


def test_observations_require_forward_confirmation_and_new_quotes(tmp_path):
    book = Book(tmp_path/"test.db")
    engine = Engine(book, production=True)
    study = Observations(engine)
    at = HOUR*100
    def quote(t, seq, bid):
        return Quote("BTCUSDT", SOURCE, VENUE, "USDT", t,t,seq,D(bid),D(100),D(bid)+D(".01"),D(100))
    def row():
        return book.db.execute("SELECT * FROM setup_observations").fetchone()
    with book.db:
        book.db.execute("INSERT INTO setup_observations(symbol,frame,anchor,expires,side,zone,level,risk,created,status) "
                        "VALUES ('BTCUSDT','1h',?,?, 'BUY',1,100,2,?,'WAIT')",(at,at+HOUR,at))
    prev = Bar(at-FIVE,100.2,101,99,100,1)
    candle = Bar(at,100,101,99,100.3,1)
    study.confirm(quote(at,1,100),prev,prev,at,at)
    assert row()["status"] == "WAIT"
    at += FIVE
    study.confirm(quote(at,2,100),prev,candle,at,at)
    assert row()["status"] == "READY"
    study.advance(quote(at,3,100),at)
    assert not row()["entry"]
    study.advance(quote(at+300,4,100),at+300)
    assert row()["status"] == "OPEN"
    study.advance(quote(at+500,5,103),at+500)
    assert row()["protected"]
    study.advance(quote(at+600,6,105),at+600)
    assert row()["status"] == "EXIT"
    study.advance(quote(at+900,7,105),at+900)
    assert row()["status"] == "CLOSED" and row()["pnl"] > 0
    assert tuple(book.db.execute("SELECT entry_seq,exit_seq FROM setup_evidence").fetchone()) == (4,7)
    assert not engine.paper.open_orders() and not engine.paper.positions()
    book.db.close()
