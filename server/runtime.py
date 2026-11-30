import asyncio
import os
from contextlib import contextmanager


@contextmanager
def execution_lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.resolve().with_suffix(path.suffix + ".runtime.lock")
    with lock.open("a+b") as file:
        file.seek(0, os.SEEK_END)
        if file.tell() == 0:
            file.write(b"\0")
            file.flush()
        file.seek(0)
        if os.name == "nt":
            import msvcrt

            def acquire():
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)

            def release():
                msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            def acquire():
                fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

            def release():
                fcntl.flock(file.fileno(), fcntl.LOCK_UN)
        try:
            acquire()
        except OSError as exc:
            raise RuntimeError("Another Paper Desk process owns this database.") from exc
        try:
            yield
        finally:
            file.seek(0)
            release()


async def maintain_orders(engine, clock):
    while True:
        engine.paper.expire(clock())
        await asyncio.sleep(1)
