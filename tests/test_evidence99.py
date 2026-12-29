import json

from server import evidence99 as e


def test_symbol_replay_and_incomplete_archive(tmp_path, monkeypatch):
    monkeypatch.setattr(e, "ROOT", tmp_path)
    for n in (93, 94, 95):
        (tmp_path / f"phase{n}").mkdir()
    method = dict(mode="zone", target=2, cuts=dict(symbol=dict(
        ETHUSDT=dict(closed=34, net=3, stress=-2))))
    (tmp_path / "phase93/report.json").write_text(json.dumps(dict(
        at=1, groups=dict(HOLD=dict(methods=[method])))))
    (tmp_path / "phase94/report.json").write_text("{")
    report = e.history("ETHUSDT", "range")
    assert report["93"]["HOLD"][0]["stress"] == -2
    assert "94" not in report
    assert e.history("BTCUSDT", "range")["93"]["HOLD"] == []


def test_archive_uses_only_evaluated_windows_and_retains_failed_gate():
    row = dict(name="full", values=dict(dev=dict(net=1), test=dict(net=-1)))
    study = dict(phase=75, failed=True, tables=[dict(group="all", rows=[row], evaluated=["test"])])
    assert e.archive(dict(studies=[study]), "75-full") == dict(positive=0, windows=1, failed=True)


def test_forward_stale_paused_or_missing_quote_is_unavailable():
    data = dict(paused=False, error=None, start=1, last=100, gaps=0, pending={},
                quotes=dict(BTCUSDT=dict(valid=150)),
                books=dict(B=dict(sells=1, realized=-1, positions=dict(BTCUSDT={}))))
    assert e.forward(data, "BTCUSDT", 120)["holding"]
    assert e.forward(data, "BTCUSDT", 150) is None
    assert e.forward(dict(data, paused=True), "BTCUSDT", 120) is None
    assert e.forward(data, "ETHUSDT", 120) is None
