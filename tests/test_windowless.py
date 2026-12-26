import os
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.skipif(os.name != "nt", reason="Windows GUI startup")
def test_windowless_workers(tmp_path):
    root = Path(__file__).resolve().parents[1]
    if not (root / ".venv/Lib/site-packages").is_dir():
        pytest.skip("Requires the installed Windows virtual environment")
    probe = tmp_path / "probe.py"
    probe.write_text(r'''
import ctypes
import multiprocessing as mp
import sys
import traceback
from pathlib import Path

def verify():
    assert not ctypes.windll.kernel32.GetConsoleWindow()
    import server.phase15_start
    import server.phase16
    import server.phase35
    import server.phase30
    import server.phase29
    import server.phase28
    import server.phase27
    import server.phase26
    import server.phase25
    import server.phase24
    import server.phase23
    import server.phase22
    import server.phase21
    import server.phase20
    import server.phase19
    import server.phase18
    import server.phase17
    import server.strategy_forward
    import server.gap_recovery

def check(module, **options):
    assert options["run_name"] == "__main__"
    assert sys.argv == {"server.forward_watch": ["server.forward_watch", "watch"],
                        "server.phase16": ["server.phase16"],
                        "server.phase35": ["server.phase35"],
                        "server.phase30": ["server.phase30"],
                        "server.phase29": ["server.phase29"],
                        "server.phase28": ["server.phase28"],
                        "server.phase27": ["server.phase27"],
                        "server.phase26": ["server.phase26"],
                        "server.phase25": ["server.phase25"],
                        "server.phase24": ["server.phase24"],
                        "server.phase23": ["server.phase23"],
                        "server.phase22": ["server.phase22"],
                        "server.phase21": ["server.phase21"],
                        "server.phase20": ["server.phase20"],
                        "server.phase19": ["server.phase19"],
                        "server.phase18": ["server.phase18"],
                        "server.phase17": ["server.phase17"],
                        "server.phase15_start": ["server.phase15_start"]}[module]
    verify()
    if module == "server.forward_watch":
        worker = mp.get_context("spawn").Process(target=verify)
        worker.start()
        worker.join(45)
        assert worker.exitcode == 0, worker.exitcode

if __name__ == "__main__":
    result = Path(__file__).with_suffix(".txt")
    try:
        sys.path.insert(0, str(Path.cwd()))
        import paperdesk_windowless as launcher
        launcher.runpy.run_module = check
        launcher.launch("phase15")
        launcher.launch("phase16")
        launcher.launch("phase35")
        launcher.launch("phase30")
        launcher.launch("phase29")
        launcher.launch("phase28")
        launcher.launch("phase27")
        launcher.launch("phase26")
        launcher.launch("phase25")
        launcher.launch("phase24")
        launcher.launch("phase23")
        launcher.launch("phase22")
        launcher.launch("phase21")
        launcher.launch("phase20")
        launcher.launch("phase19")
        launcher.launch("phase18")
        launcher.launch("phase17")
        launcher.launch("shadow")
        result.write_text("ok")
    except Exception:
        result.write_text(traceback.format_exc())
        raise
''', encoding="utf8")
    result = probe.with_suffix(".txt")
    exe = Path(sys.base_prefix) / "pythonw.exe"
    process = subprocess.run([exe, "-I", "-S", probe], cwd=root, timeout=90)
    assert process.returncode == 0 and result.read_text() == "ok", result.read_text()
