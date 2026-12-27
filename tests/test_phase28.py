import asyncio
from fastapi import Response
import server.phase28 as center


def test_single_refresh(monkeypatch,tmp_path):
    calls = []
    def build():
        calls.append(1)
        return dict(at=center.now_ms())
    monkeypatch.setattr(center,"ROOT",tmp_path)
    monkeypatch.setattr(center,"news_monitor",lambda:asyncio.sleep(3600))
    monkeypatch.setattr(center,"monitor37",lambda state:asyncio.sleep(3600))
    monkeypatch.setattr(center,"monitor46",lambda state:asyncio.sleep(3600))
    monkeypatch.setattr(center,"monitor60",lambda state:asyncio.sleep(3600))
    monkeypatch.setattr(center,"monitor62",lambda state:asyncio.sleep(3600))
    monkeypatch.setattr(center,"research",build)
    async def check():
        async with center.lifespan(center.app):
            response = Response()
            assert await center.forward37(response) is None and response.status_code == 503
            center.app.state.forward37 = {"at": 1}
            assert await center.forward37(Response()) == {"at": 1}
            await asyncio.gather(*[center.center(Response()) for _ in range(4)])
    asyncio.run(check())
    assert len(calls)==1
    assert all(r.methods=={"GET"} for r in center.app.routes if getattr(r,"methods",None))


def test_arena_read_only(tmp_path,monkeypatch):
    from fastapi import HTTPException
    import pytest
    from server import contract38
    monkeypatch.setattr(contract38, "ROOT", tmp_path)
    with pytest.raises(HTTPException) as err:
        center.arena38(Response())
    assert err.value.status_code == 503 and not list(tmp_path.iterdir())


def test_comparison_requires_both_cohorts(tmp_path,monkeypatch):
    import pytest
    from fastapi import HTTPException
    from server import allocation39
    monkeypatch.setattr(allocation39, "ROOT", tmp_path)
    path = tmp_path/"comparison.json"
    path.write_text('{"version":1,"daily":{"rows":[]}}')
    with pytest.raises(HTTPException) as err:
        center.allocation39(Response())
    assert err.value.status_code == 503


def test_exit_report_never_builds_on_read(tmp_path,monkeypatch):
    import pytest
    from fastapi import HTTPException
    from server import exits40
    monkeypatch.setattr(exits40, "REPORT", tmp_path/"absent.json")
    with pytest.raises(HTTPException) as err:
        center.exits40(Response())
    assert err.value.status_code == 503 and not list(tmp_path.iterdir())


def test_rotation_report_fails_closed(tmp_path, monkeypatch):
    import pytest
    from fastapi import HTTPException
    from server import selection41
    path = tmp_path/"report.json"
    monkeypatch.setattr(selection41,"REPORT",path)
    path.write_text('{"version":1,"rows":[]}')
    with pytest.raises(HTTPException) as err:
        center.rotation41(Response())
    assert err.value.status_code == 503


def test_transfer_api_no_side_effects(tmp_path,monkeypatch):
    import pytest
    from fastapi import HTTPException
    from server import phase42
    monkeypatch.setattr(phase42,"REPORT",tmp_path/"absent.json")
    with pytest.raises(HTTPException) as err:
        center.validation42(Response())
    assert err.value.status_code == 503 and not list(tmp_path.iterdir())


def test_regime_api_no_implicit_replay(tmp_path,monkeypatch):
    import pytest
    from fastapi import HTTPException
    from server import phase43
    monkeypatch.setattr(phase43,"REPORT",tmp_path/"absent.json")
    with pytest.raises(HTTPException) as err:
        center.regimes43(Response())
    assert err.value.status_code == 503 and not list(tmp_path.iterdir())


def test_audit_api_read_only(tmp_path,monkeypatch):
    import pytest
    from fastapi import HTTPException
    from server import phase44
    monkeypatch.setattr(phase44,"REPORT",tmp_path/"absent.json")
    with pytest.raises(HTTPException) as err:
        center.audit44(Response())
    assert err.value.status_code == 503 and not list(tmp_path.iterdir())
