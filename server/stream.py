import asyncio
import json

from fastapi.encoders import jsonable_encoder

from .engine import now_ms


async def desk_events(engine, disconnected, *, period=0.5):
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
        await asyncio.sleep(period)
        quiet += period
