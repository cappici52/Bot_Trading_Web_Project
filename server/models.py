from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Strategy = Literal["trend", "reversion", "momentum", "regime"]
MINUTE = 60_000
WARMUP = 80


@dataclass(frozen=True)
class Asset:
    symbol: str
    label: str
    category: str
    provider: str | None
    currency: str


ASSETS = {asset.symbol: asset for asset in [
    Asset("BTCUSDT", "Bitcoin", "Crypto", "Binance", "USDT"),
    Asset("ETHUSDT", "Ethereum", "Crypto", "Binance", "USDT"),
    Asset("SOLUSDT", "Solana", "Crypto", "Binance", "USDT"),
    Asset("AAPL", "Apple", "US stocks", "Alpaca IEX", "USD"),
    Asset("SPY", "SPDR S&P 500 ETF", "US stocks", "Alpaca IEX", "USD"),
    Asset("GLD", "SPDR Gold Shares", "Gold ETFs", "Alpaca IEX", "USD"),
    Asset("IAU", "iShares Gold Trust", "Gold ETFs", "Alpaca IEX", "USD"),
    Asset("XAU/USD", "Spot gold", "Unavailable markets", None, "USD"),
    Asset("SET:PTT", "PTT · Thailand", "Unavailable markets", None, "THB"),
]}


@dataclass(frozen=True)
class Bar:
    time: int
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class Tick:
    symbol: str
    time: int
    price: float


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    usdt_capital: float = Field(10_000, ge=100, le=1e9)
    usd_capital: float = Field(10_000, ge=100, le=1e9)
    strategy: Strategy = "regime"
    signal_mode: Literal["technical", "hybrid"] = "technical"
    auto_trade: bool = False
    allocation_pct: float = Field(10, gt=0, le=100)
    max_exposure_pct: float = Field(50, gt=0, le=100)
    max_drawdown_pct: float = Field(10, gt=0, le=100)
    risk_per_trade_pct: float = Field(0.5, gt=0, le=100)
    daily_loss_pct: float = Field(2, gt=0, le=100)
    max_positions: int = Field(5, ge=1, le=100)
    stop_loss_pct: float = Field(2, gt=0, le=100)
    take_profit_pct: float = Field(4, gt=0, le=1000)
    trailing_stop_pct: float = Field(2, ge=0, le=100)
    fee_bps: float = Field(10, ge=0, le=500)
    spread_bps: float = Field(4, ge=0, le=500)
    slippage_bps: float = Field(3, ge=0, le=500)
    latency_ms: int = Field(250, ge=0, le=30_000)
    refresh_interval_ms: int = Field(500, ge=250, le=5_000)

    def capital(self, currency: str) -> float:
        return self.usdt_capital if currency == "USDT" else self.usd_capital

    def fill_price(self, mark: float, side: str) -> float:
        friction = (self.spread_bps / 2 + self.slippage_bps) / 10_000
        return mark * (1 + friction if side == "BUY" else 1 - friction)

    def fee(self, notional: float) -> float:
        return notional * self.fee_bps / 10_000

    def exit_levels(self, entry: float, peak: float) -> tuple[float, float, float | None]:
        return (entry * (1 - self.stop_loss_pct / 100),
                entry * (1 + self.take_profit_pct / 100),
                peak * (1 - self.trailing_stop_pct / 100) if self.trailing_stop_pct else None)

    def exit_reason(self, mark: float, entry: float, peak: float) -> str | None:
        stop, target, trailing = self.exit_levels(entry, peak)
        if mark <= stop:
            return "Stop loss"
        if mark >= target:
            return "Take profit"
        if trailing is not None and mark <= trailing:
            return "Trailing stop"
        return None
