"""Windows sign-in entrypoint for the existing dedicated local study."""
import logging
import os
import socket
from logging.handlers import RotatingFileHandler
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "phase15.sqlite3"


def start():
    study = DB.parent / (DB.name + ".phase15")
    required = [DB, ROOT/"web"/"dist"/"index.html", *(study/f"{name}.sqlite3" for name in ("study","active","passive"))]
    if not all(path.is_file() for path in required):
        raise RuntimeError("Phase 15 files missing. Automatic startup did not create a replacement study.")
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1",8778))
        except OSError:
            logging.info("Port 8778 unavailable. Leaving the running process alone.")
            return
    os.environ["PAPER_DB"] = str(DB)
    uvicorn.run("server.main:app", host="127.0.0.1", port=8778, access_log=False, log_config=None)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(DB.parent/"phase15-startup.log",
                                                      maxBytes=500_000,backupCount=2,encoding="utf8")])
    logging.getLogger("httpx").setLevel(logging.WARNING)
    try:
        start()
    except Exception:
        logging.exception("Phase 15 startup failed")
        raise
