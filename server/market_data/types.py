from dataclasses import dataclass
from decimal import Decimal

LIVE_INTERVALS = {"1m": 60_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}
INTERVALS = {**LIVE_INTERVALS, "15m": 900_000}
QUOTE_TTL_MS = 5_000


@dataclass(frozen=True)
class Quote:
    symbol: str
    source: str
    venue: str
    currency: str
    event_time: int
    received_at: int
    sequence: int
    bid: Decimal
    bid_size: Decimal
    ask: Decimal
    ask_size: Decimal
    clock_offset_ms: int = 0

    def current(self, now: int) -> bool:
        return 0 <= now - self.received_at <= QUOTE_TTL_MS
