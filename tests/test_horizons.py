from contextlib import ExitStack

from server.horizons import Accounts, STYLES, MINUTE


def test_six_isolated_accounts_halt_and_restart(tmp_path):
    with ExitStack() as stack:
        desk = Accounts(tmp_path,stack)
        assert list(desk.arms)==list("ABCDEF")
        assert len({a.book.path for a in desk.arms.values()})==6
        assert not desk.tick(MINUTE)
        assert not desk.started
        assert all(desk.equity(r,MINUTE)==10000 for r in STYLES)
        desk.halt(True)
    with ExitStack() as stack:
        desk = Accounts(tmp_path,stack)
        assert desk.source.halted and all(a.halted for a in desk.arms.values())
        desk.halt(False)
        assert all(a.bot_mode=="RUNNING" for a in desk.arms.values())
        assert not desk.tick(2*MINUTE)
