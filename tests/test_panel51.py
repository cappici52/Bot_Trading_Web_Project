import pytest
from server import panel51 as p
from server import archive51 as a


def test_cohorts_and_limits():
    assert set(a.EXTRA).isdisjoint(p.SYMBOLS)
    assert p.dates(True)[-1]+p.DAY < p.dates(False)[0]
    assert p.dates(False)[-1]+p.DAY < p.END
    assert [p.classify(x) for x in (-.1,0,.1)]==["bear","flat","bull"]
    with pytest.raises(ValueError):
        p.inputs("ETHUSDT",True)


def test_checksum_before_parse(tmp_path):
    month = a.MONTHS[0]
    path = tmp_path/a.name(a.BTC,month)
    path.write_bytes(b"broken")
    (tmp_path/(path.name+".CHECKSUM")).write_text("invalid")
    with pytest.raises(ValueError,match="Invalid archive"):
        p.hourly(a.BTC,tmp_path,[month])


def test_registration_fails_closed(tmp_path,monkeypatch):
    monkeypatch.setattr(a,"ROOT",tmp_path)
    a.register()
    a.register()
    (tmp_path/"protocol.json").write_text("{}")
    with pytest.raises(ValueError):
        a.register()
