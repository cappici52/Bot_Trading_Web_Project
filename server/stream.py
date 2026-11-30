import asyncio
import json

from fastapi.encoders import jsonable_encoder

from .engine import now_ms


async def desk_events(engine, disconnected, *, period=None):
    previous = None
    quiet = 0
    while not await disconnected():
        payload = json.dumps(jsonable_encoder(engine.snapshot(now_ms())), separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False)
        if payload != previous:
            yield f"event: state\ndata: {payload}\n\n"
            previous, quiet = payload, 0
        elif quiet >= 15:
            yield ": heartbeat\n\n"
            quiet = 0
        interval = engine.settings.refresh_interval_ms / 1_000 if period is None else period
        await asyncio.sleep(interval)
        quiet += interval
