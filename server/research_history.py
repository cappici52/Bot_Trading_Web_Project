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


async def fetch_history(client, start, end):
    venue_time = int((await get(client, "time"))["serverTime"])
    if start % HOUR or end % HOUR or not 0 < end - start <= 730 * 24 * HOUR or end > venue_time // HOUR * HOUR:
        raise ValueError("Choose up to 730 days of already closed hourly candles.")
    result = {}
    for symbol in SYMBOLS:
        bars = []
        for cursor in range(start, end, 1_000 * HOUR):
            count = min(1_000, (end - cursor) // HOUR)
            rows = await get(client, "klines", symbol=symbol, interval="1h", startTime=cursor,
                             endTime=cursor + count * HOUR - 1, limit=count)
            page = [candle(row[0], row[1:6], "1h") for row in rows]
            if [bar.time for bar in page] != list(range(cursor, cursor + count * HOUR, HOUR)):
                raise ValueError(f"Incomplete historical candle page for {symbol} at {cursor}.")
            bars.extend(page)
            await asyncio.sleep(0.25)
        result[symbol] = [astuple(bar) for bar in bars]
    return {"source": "Binance", "timeframe": "1h", "start": start, "end": end, "bars": result}


async def download(start, end, output):
    if output.exists():
        raise FileExistsError(output)
    async with httpx.AsyncClient(timeout=15) as client:
        history = await fetch_history(client, start, end)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as handle:
        json.dump(history, handle, separators=(",", ":"), allow_nan=False)
    print(f"Saved {len(history['bars'][SYMBOLS[0]])} closed Binance candles per asset to {output}")


def main():
    parser = argparse.ArgumentParser(description="Fetch closed Binance candles for isolated model research.")
    parser.add_argument("--start", required=True, type=day_start, help="First UTC day (YYYY-MM-DD)")
    parser.add_argument("--end", required=True, type=day_start, help="Exclusive UTC end day (YYYY-MM-DD)")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        asyncio.run(download(args.start, args.end, args.output))
    except (ValueError, OSError, httpx.HTTPError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
