import argparse
import asyncio
import json
from dataclasses import astuple
from datetime import UTC, date, datetime, time
from pathlib import Path

import httpx

from .market_data.binance import SYMBOLS, candle, get
from .market_data.types import INTERVALS

HOUR = INTERVALS["1h"]


def day_start(value):
    return int(datetime.combine(date.fromisoformat(value), time.min, UTC).timestamp() * 1_000)


async def fetch_history(client, start, end, timeframe="1h"):
    if timeframe not in ("1h", "15m", "4h"):
        raise ValueError("Unsupported research interval")
    step = INTERVALS[timeframe]
    venue_time = int((await get(client, "time"))["serverTime"])
    if start % step or end % step or not 0 < end - start <= 730 * 24 * HOUR or end > venue_time // step * step:
        raise ValueError("Choose up to 730 days of already closed candles.")
    result = {}
    for symbol in SYMBOLS:
        bars = []
        for cursor in range(start, end, 1_000 * step):
            count = min(1_000, (end - cursor) // step)
            rows = await get(client, "klines", symbol=symbol, interval=timeframe, startTime=cursor,
                             endTime=cursor + count * step - 1, limit=count)
            page = [candle(row[0], row[1:6], timeframe) for row in rows]
            if [bar.time for bar in page] != list(range(cursor, cursor + count * step, step)):
                raise ValueError(f"Incomplete historical candle page for {symbol} at {cursor}.")
            bars.extend(page)
            await asyncio.sleep(0.25)
        result[symbol] = [astuple(bar) for bar in bars]
    return {"source": "Binance", "timeframe": timeframe, "start": start, "end": end, "bars": result}


async def download(start, end, output, timeframe="1h"):
    if output.exists():
        raise FileExistsError(output)
    async with httpx.AsyncClient(timeout=15) as client:
        history = await fetch_history(client, start, end, timeframe)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as handle:
        json.dump(history, handle, separators=(",", ":"), allow_nan=False)
    print(f"Saved {len(history['bars'][SYMBOLS[0]])} closed Binance candles per asset to {output}")


def main():
    parser = argparse.ArgumentParser(description="Fetch closed Binance candles for isolated model research.")
    parser.add_argument("--start", required=True, type=day_start, help="First UTC day (YYYY-MM-DD)")
    parser.add_argument("--end", required=True, type=day_start, help="Exclusive UTC end day (YYYY-MM-DD)")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--timeframe", choices=["1h", "15m", "4h"], default="1h")
    args = parser.parse_args()
    try:
        asyncio.run(download(args.start, args.end, args.output, args.timeframe))
    except (ValueError, OSError, httpx.HTTPError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
