import pandas as pd
import pytest

from server.models import Settings
from server.research_history import HOUR
from server.strategy_audit import attribution, entry_actions, paired_entry_returns
from server.walkforward import score


def test_exit_comparison_reuses_exact_entry_and_tech_exit():
    prices = [100 + i for i in range(10)]
    frame = pd.DataFrame({"time": [HOUR * i for i in range(10)], "open": prices, "high": prices,
                          "low": prices, "close": prices})
    actions = ["BUY", "HOLD", "BUY", "HOLD", "HOLD", "HOLD", "HOLD", "SELL", "HOLD", "HOLD"]
    settings = Settings(latency_ms=0, fee_bps=0, spread_bps=0, slippage_bps=0, trailing_stop_pct=0,
                        take_profit_pct=100)
    matched = paired_entry_returns(frame, actions, 0, len(frame), settings)
    assert len(matched) == 1
    assert matched[0] == pytest.approx({"original": 7 / 101, "three_bars": 3 / 101, "six_bars": 6 / 101})


def test_attribution_reconciles_costs_and_splits_protective_stops():
    frame = pd.DataFrame({"time": [HOUR * i for i in range(5)], "open": [100, 100, 103, 102, 102],
                          "high": [100, 105, 103, 102, 102], "low": [100, 100, 101, 102, 102],
                          "close": [100, 104, 102, 102, 102]})
    settings = Settings(latency_ms=0, take_profit_pct=100)
    result = score(frame, ["BUY", "HOLD", "HOLD", "HOLD", "HOLD"], 0, len(frame), settings, "USDT", "1h")
    [item] = attribution(result, {HOUR: "trending"}, frame, settings)
    assert item["exit"] == "Trailing stop"
    assert item["gross"] - item["fees"] - item["friction"] == pytest.approx(item["net"])
    assert item["net"] == pytest.approx(result["trades"][0]["net_pnl"])


def test_entry_filter_never_changes_technical_exits_or_uses_future_volatility():
    frame = pd.DataFrame({"close": [115] * 170, "ema_50": [110] * 170, "ema_200": [100] * 170,
                          "atr": [2] * 169 + [20]})
    actions = ["BUY"] * 169 + ["SELL"]
    result = entry_actions(frame, actions, "trend_and_low_volatility")
    assert result == entry_actions(frame.iloc[:-1], actions[:-1], "trend_and_low_volatility") + ["SELL"]
    assert result[-2:] == ["BUY", "SELL"]
