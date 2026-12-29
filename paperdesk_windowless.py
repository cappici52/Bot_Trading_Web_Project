"""Windows sign-in entry point, launched by the base GUI interpreter with -I -S."""
import os
from pathlib import Path
import runpy
import site
import sys
import traceback

ROOT = Path(__file__).resolve().parent


def launch(task):
    os.chdir(ROOT)
    packages = ROOT / ".venv" / "Lib" / "site-packages"
    if not packages.is_dir():
        raise RuntimeError("Missing Paper Desk virtual environment")
    sys.path.insert(0, str(ROOT))
    site.addsitedir(str(packages))
    module, args = {
        "phase15": ("server.phase15_start", []),
        "phase16": ("server.phase16", []),
        "phase98": ("server.phase98", []),
        "phase35": ("server.phase35", []),
        "phase30": ("server.phase30", []),
        "phase29": ("server.phase29", []),
        "phase28": ("server.phase28", []),
        "phase27": ("server.phase27", []),
        "phase26": ("server.phase26", []),
        "phase25": ("server.phase25", []),
        "phase24": ("server.phase24", []),
        "phase23": ("server.phase23", []),
        "phase22": ("server.phase22", []),
        "phase21": ("server.phase21", []),
        "phase20": ("server.phase20", []),
        "phase19": ("server.phase19", []),
        "phase18": ("server.phase18", []),
        "phase17": ("server.phase17", []),
        "shadow": ("server.forward_watch", ["watch"]),
    }[task]
    sys.argv = [module, *args]
    runpy.run_module(module, run_name="__main__", alter_sys=True)


if __name__ == "__main__":
    try:
        launch(sys.argv[1])
    except Exception:
        with (ROOT / "data" / "windowless-startup.log").open("a", encoding="utf8") as log:
            traceback.print_exc(file=log)
        raise
