# Phase 28 · Frozen BTC diagnostic v1

Final warm-up correction before evaluation. Monday execution excludes Sunday. A 200-day average lagged 20 days needs 221 prior calendar days including the excluded day. Start the earlier test on 2018-09-24, the first eligible Monday. Extend the development warm-up by one day without changing the evaluation dates.

Coverage amendment before computing returns. Both Binance daily rows on 2018-02-08 had a close timestamp only about 28 minutes after open. Discard that day and all earlier rows. Begin warm-up on 2018-02-09 and test on the first Monday with 220 complete prior days, 2018-09-17. All other parameters and the end stay fixed.

Record before requesting the earlier sample. No parameter search, orders or promotion. Compare BTCUSDT and ETHUSDT separately. ETH is a single altcoin control. Development uses Monday opens 2022-01-03 through liquidation 2024-06-10. The reverse-time holdout uses Monday opens 2018-05-07 through liquidation 2020-10-26. Reserve 2017-09-01 onward for indicator warm-up. This earlier sample is outside the saved Phase 9–27 study windows and cannot substitute for future observation.

Use closes through Saturday, a full UTC day before Monday's open. Require contiguous bars. Compare cash and buy-and-hold with three weekly long-only rules.

1. Trend holds while price exceeds its 200-day simple moving average.
2. Pause applies trend but waits in cash if trailing 20-day realized daily volatility exceeds 4%.
3. Switch applies trend in rising 200-day average conditions (20-day slope positive). Otherwise use a rebound rule only when price is at least 5% below its 20-day average and the last seven-day return is positive. The same volatility veto applies to both branches.

Charge 15 bp per side and stress at 22.5 bp on actual purchases and sales with terminal liquidation. Mark daily opens. Use 10,000 four-week moving block draws of weekly paired excess over hold with adjusted lower tail 0.025/6. Continue BTC research only for positive net and stress, total above hold, drawdown at least 30% lower than hold and positive adjusted lower bound in BOTH BTC periods. No automated trading. Do not refit after inspecting the earlier sample.

Separately inspect Phase 25 replay wins and losses by regime and number of positive timeframes, using only the pre-existing labels. These signals overlap across methods, assets and horizons. Descriptive evidence only. Compare the previously recorded development and held rank correlations in Phase 27. Never read unpublished confirmations.
