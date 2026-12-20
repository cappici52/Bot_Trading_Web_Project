"""Supervise the isolated forward study. Never touch the main paper account."""
import argparse
import asyncio
import logging
import multiprocessing as mp
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from .runtime import execution_lock

ROOT = Path(__file__).resolve().parents[1] / "data" / "strategy-forward"
STALL_SECONDS = 60


def configure_log(directory):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(directory / "watchdog.log", maxBytes=500_000, backupCount=2)])


def worker(directory, pulse):
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(directory / "collector.log", maxBytes=500_000, backupCount=2)])
    from .strategy_forward import collect

    def beat():
        pulse.value = time.monotonic()

    try:
        asyncio.run(collect(directory, beat))
    except (ValueError, RuntimeError) as exc:
        # An existing owner or a mismatched protocol must not trigger another run.
        logging.error("Collector blocked: %s", exc)
        return
    except Exception:
        logging.exception("Collector failed")
        raise


def run_once(directory, stop):
    ctx = mp.get_context("spawn")
    pulse = ctx.RawValue("d", time.monotonic())
    child = ctx.Process(target=worker, args=(directory, pulse))
    child.start()
    logging.info("Started collector PID %s", child.pid)
    try:
        while child.is_alive():
            child.join(2)
            if stop.exists():
                return False
            if time.monotonic() - pulse.value > STALL_SECONDS:
                logging.error("Collector heartbeat stalled")
                return True
        # Normal return includes provider refusal. Never retry a denied feed.
        logging.warning("Collector exited with code %s", child.exitcode)
        return child.exitcode != 0
    finally:
        if child.is_alive():
            child.terminate()
            child.join(5)
            if child.is_alive():
                child.kill()
                child.join()
        child.close()


def supervise(directory):
    stop = directory / "paused"
    with execution_lock(directory / "watchdog"):
        configure_log(directory)
        delay = 10
        while not stop.exists():
            start = time.monotonic()
            if not run_once(directory, stop):
                break
            if time.monotonic() - start > 300:
                delay = 10
            logging.warning("Restarting in %s seconds", delay)
            for _ in range(delay):
                if stop.exists():
                    return
                time.sleep(1)
            delay = min(300, delay * 2)
        logging.info("Supervision stopped")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("watch", "pause", "resume"))
    parser.add_argument("--directory", type=Path, default=ROOT)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    stop = args.directory / "paused"
    if args.command == "pause":
        stop.touch()
        return
    if args.command == "resume":
        stop.unlink(missing_ok=True)
    try:
        supervise(args.directory)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
