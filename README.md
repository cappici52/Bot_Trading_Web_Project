# Paper Desk

[คู่มือภาษาไทย](README.th.md)

The live desk refreshes local plan snapshots before their reported deadlines. Expired quotes still clear the plan and chart levels. The evidence panel shows book B’s last recorded completed totals with a timestamp inside the panel. Those totals cannot substitute for live exposure.

## Phase 101 — Daily Breakout and Swing across six assets

On [Live Desk](http://127.0.0.1:8778/?lang=en), select BTC, ETH, SOL, BNB, XRP or LTC. Open **Trading plans ↓** and **Phase 101**. Compare daily breakouts and 1h, 4h or daily swings. The grid covers all five live scan intervals. BNB, XRP and LTC have an independent Binance Spot feed and a paper observation journal. They cannot submit orders to the main portfolio. Missing or stale quotes suppress scenarios. Phase 92–98 and Phase 100 remain scoped to their original assets.

Build the web app and start the dedicated Phase 15 service as before. Its Windows startup entry runs both feeds, including when the browser is closed. The additional markets need no keys or subscription. To reproduce research, run `python -m server.archive101` then `python -m server.phase101` from the project environment. The first command downloads missing Binance Spot minute archives, verifies checksums and reuses existing archives. Keep data/phase101 outside Git. The second command verifies files again and replaces the report atomically. The read-only API is `/api/plans101`.

The replay covers January 2022 through July 2025, with warm-up from November 2021. Skip incomplete UTC days and restart warm-up after gaps. Use [Phase 100 rules and costs](docs/phase100.md) with fixed reference ticks (BNB 0.1, XRP 0.0001 and others 0.01 USDT), adjusting the weekly lower bound for 24 comparisons. Stability requires the historical gates plus at least ten closes and positive net mean in every calendar year, including partial 2025. The split on April 1, 2024 excludes crossing trades from the two subperiods. The longer replay overlaps Phase 100 and the hypotheses were selected after earlier results. Do not pool those counts or treat the replay as independent validation. Forward observations are separate.

## Phase 100 — Plan performance

Open [Chart & plans](http://127.0.0.1:8778/?lang=en) and expand **Phase 100 · Plan ranking**. Choose replay or forward, search for a symbol, frame or plan, or show only groups passing both sets. Each card shows net wins and mean return per closed observation. Expand costs for target hit rates, exits, drawdown and BTC regime results. Blank means unavailable. The latest chart uses 60 consecutive closed bars for scanner indicators so the observer and replay can reproduce its levels. The technical score and Phase 93–98 context stay separate from these measurements.

After building the web app, run the existing dedicated Phase 15 service with its existing database. Its Windows sign-in launcher also starts the observer. The worker samples the existing Binance feed without the browser. For a local replay use `python -m server.backtest100` with the verified Phase 61 archives present. See [method, limitations and criteria](docs/phase100.md). The read-only endpoint is `/api/plans100`. No model promotion, orders, subscription or separate service.

## Phase 99 — Multiple scenarios

Open [Chart & plans](http://127.0.0.1:8778/?lang=en) with Phase 15 running. After updating, build the frontend and restart the desk backend once. Select BTC, ETH or SOL and **Trading plans ↓**. Pick 5m, 15m, 1h, 4h or 1d, filter by side, pin a card until candle close, plot levels or save a journal note. The independent Phase 92 plan below the grid comes from port 8798. Phase 98 runs on 8799. No new worker, account, subscription or orders.

Each scan uses a fresh Binance quote and consecutive closed candles. Up to eight alternatives use 15-bar zones, breakout one tick above the high, bullish pullback to the mean, swing above 20-bar support on hourly or longer frames, and mean reversion one ATR below the mean. Duplicate or unavailable levels are omitted. SELL models downside only. BUY sizes are separate estimates against the same paper budget. The trail shown is the initial hypothetical stop at TP1. Pinning does not execute or manage positions.

Expand **Inspect evidence 93–98** and each card’s reasoning. The local read-only endpoint `/api/evidence99?symbol=BTCUSDT` reads existing data/phase93 through phase97 reports and the Phase 98 snapshot. Phase 93 compares the current daily action and coin across replay methods with at least 30 closes. A weak or missing zone TP2 result under doubled costs adds a caution. Phase 96 routes by closed BTC hourly data and prioritizes broadly aligned scenarios. Phase 94 checks the routed strategy archive, Phase 95 checks its worst and stressed windows, Phase 96 checks the regime sample and net result, Phase 97 checks earlier router quarters and Phase 98 checks book B exposure, exits and realized profit. Missing reports remain unavailable. These contextual warnings do not change technical points or validate new scenarios. No win probability is inferred. Run `node --experimental-strip-types --test technical.test.mjs daily92.test.mjs` in web for scanner tests.

Paper Desk is a local paper-trading terminal. The mandatory additional monthly operating cost is **$0**. It uses React, Vite, TypeScript, Tailwind CSS and TradingView Lightweight Charts for the dashboard, and FastAPI, SQLite, asyncio, Pandas and NumPy for market data, execution and research. All balances and fills are simulated in the local database. No broker order, paid service, cloud deployment, subscription upgrade, credit card, or AI API is required.

## Install and start

Install Node.js 22.12+ with npm, Python 3.12+ with pip and venv, and Git if cloning. Some Linux distributions package venv separately (for example, `python3-venv`). The first startup downloads the free dependencies. An internet connection is required for production market data.

    git clone https://github.com/cappici52/Bot_Trading_Web_Project.git
    cd Bot_Trading_Web_Project

**Windows PowerShell**

    powershell -ExecutionPolicy Bypass -File .\start.ps1

**macOS and Linux**

    sh ./start.sh

Open [Paper Desk](http://127.0.0.1:8765) once the server starts. Closing the browser leaves the asyncio workers running. Keep the startup terminal and computer running. Ctrl+C stops the backend. Start one instance per database, and keep the listener on loopback. After pulling dependency changes, use `powershell -ExecutionPolicy Bypass -File .\start.ps1 -Setup` or `sh ./start.sh --setup`.

## Market data

| Market | Symbols | Production source | Access |
| --- | --- | --- | --- |
| Crypto spot | BTCUSDT, ETHUSDT, SOLUSDT | Binance public market-data WebSocket | No credentials |
| US stocks and ETFs | AAPL, SPY | Alpaca Basic IEX market-data WebSocket | Optional authorized data-only paper OAuth token |
| Gold ETFs | GLD, IAU | Alpaca Basic IEX market-data WebSocket | Same Alpaca connection |
| Spot gold and Thai stocks | XAU/USD, SET example PTT | No configured authorized free real-time feed | Unavailable |

Binance uses one timestamped depth WebSocket with closed candle streams and read-only REST warm-up. Alpaca uses one IEX WebSocket for quotes, bars and halt status on four symbols. Live valuation and paper execution require fresh bid/ask and a verified open session. Historic and delayed prices stay in the chart and research paths.

For **optional Alpaca IEX**, configure an approved OAuth application for the free paper environment using exactly `env=paper` and `scope=data` and confirm the provider returned scope `data`. Copy `.env.example` to `.env` and set `ALPACA_DATA_OAUTH_TOKEN` and `ALPACA_DATA_OAUTH_SCOPE=data` locally. Never share or commit the token. Without a qualifying token and acknowledgement of the free quote, candle and trading-status channels, equities stay unavailable. Pricing, usage limits and licensing are in [PROVIDERS.md](PROVIDERS.md).

[Binance market-data documentation](https://developers.binance.com/docs/binance-spot-api-docs/faqs/market_data_only) · [Alpaca Basic market data](https://docs.alpaca.markets/us/docs/about-market-data-api) · [Alpaca paper-only accounts](https://docs.alpaca.markets/us/docs/paper-trading) · [Alpaca IEX WebSocket](https://docs.alpaca.markets/us/docs/real-time-stock-pricing-data)

## Paper trading

1. Open **Markets**, select an asset with a fresh bid and ask, and click **Start**. Use **Buy** or **Sell** to place a local simulated market or limit order. The market tab filters by symbol and asset class and remembers your watchlist in the browser.
2. In **Settings**, set the virtual USDT and USD capital, position size, risk limits and execution costs. Capital changes adjust unallocated cash. Stocks and gold ETFs share the USD book, while crypto uses USDT.
3. Enable **Automatic paper orders** to let the backend act on confirmed hourly crypto BUY and SELL signals. HOLD creates no order. The switch defaults to off, and each backend launch starts paused.
4. Use **Portfolio** to see fresh valuations, sampled equity and drawdown by currency, open positions, and recent fills. The SQLite ledger retains all fills.
5. **Pause** cancels outstanding buys and allows exits. **Stop** also stops generating protective orders. **Emergency stop** blocks all execution and cancels pending buys. Open positions stay in the ledger. Releasing the persistent emergency stop returns the bot to Pause.

The **Paper trade plan** above the chart uses the latest closed hourly crypto signal and fresh quotes. A buy plan shows the estimated market entry after slippage, quantity capped by the same risk and cash rules as order submission, estimated total with fee, and stop and target bid levels. While holding, it shows exit levels based on the actual simulated entry and a sell estimate when an exit signal applies. A stale feed, pending order, or ineligible entry shows a wait reason. The plan is a preview and actual simulated fills can change after latency or fill in parts.

The simulator is long-only with one position per asset and no leverage. After the configured latency, market orders start from the observed ask for buys or bid for sells, then apply adverse slippage and fees. Limit orders require a crossed price and respect the limit. Each quote contributes at most 10% of its displayed size to a given order, so execution may be partial. The simulator omits exchange queue priority. Quotes expire after five seconds. Orders cannot fill during a data outage, and pending orders are cancelled on expiry or restart. Keep the system clock synchronized.

Entries are constrained by unallocated cash, per-order allocation, combined exposure, and persistent loss limits for each currency. Limits block new buys while allowing exits. Stop loss, take profit, and trailing stop watch fresh WebSocket bids while protection is enabled. They are exposed to gaps and feed interruptions. Accounts with an unpriced holding cannot accept new exposure until that holding has a fresh mark.

Your settings, halt state, cash, positions, high-water marks, closed candles, and fills persist in `data/paper.sqlite3`. Stop the backend before copying the database or opening an alternate ledger. To start a clean simulation without deleting the existing ledger, set the `PAPER_DB` environment variable to another local database file before launch.

## Historical backtests

Open **Research**, choose an asset, a closed candle interval (1h, 4h or 1d), a final holdout share and the optional UTC date range, then click **Run comparison**. The end date is inclusive. Use stored provider bars or an authorized historical CSV with the header `time,open,high,low,close,volume`. Time is ascending UTC epoch milliseconds aligned to the selected interval. The maximum is 20,000 CSV bars and a 2 MB file. CSV prices remain in research and never reach the paper order engine.

Buy-and-hold, simple EMA and the technical baseline are evaluated on three chronological validation folds and one final holdout. Every period starts with the same capital. Features use past and current closed candles. The first 200 candles warm up the indicators, each validation fold needs at least 20 candles, and the final holdout needs at least 20. Crypto datasets with gaps are rejected. For other assets the report counts irregular intervals, which can include market closures.

Technical signals use the first candle open at or after the modeled eligible time. Positive latency can skip an open when the dataset is less granular than the modeled delay. Stops use the adverse open on a gap down, a stop takes priority when both protective targets are touched in one candle, and favorable take-profit gaps receive the target price before modeled costs. Precise intrabar sequencing and queue liquidity are outside this bar model. Open positions are valued at the final close. Sharpe uses annualized bar returns with zero risk-free return and reports its annualization factor in the API. Small samples are flagged and bootstrap intervals are shown from five completed trades onward. Historical results provide no guarantee of future returns.

The results show net return, portfolio and drawdown curves, realized trade metrics, and modeled fills and costs. SQLite stores each versioned report, the settings used, and a SHA-256 fingerprint of the evaluated candles. Retrieve a saved run with `GET /api/backtests/{run_id}`. For a CSV run, retain the original file to reproduce it.

## Local model research

Install the optional free CPU training stack with the project virtual environment: `python -m pip install -c requirements.lock -r requirements-ml.txt`. In **Research → Local model research**, choose a crypto asset and a candle interval and train on closed provider candles stored locally. Training is single-threaded and uses three chronological folds, a purge between training and calibration, and a separate 20% final holdout. Features, label definition, thresholds, cost settings, candle fingerprint and library version accompany each artifact. The label is a positive net open-to-open return over three bars after simulated costs. Scores estimate that label for the tested series. The pure technical engine runs without the training stack.

Retrain using the same button after more provider candles arrive. Select a model version and compare it in **Shadow portfolio**. The champion and challenger both start with fresh balances in separate simulations on the same new period. When there is no champion the technical rules serve as the comparison. The evaluation requires 200 warm-up candles and at least 60 continuous closed candles after both artifacts' full datasets. Promotion requires at least 30 completed trades, a circular-block bootstrap 95% expectancy interval entirely above zero, positive expectancy and return when fee and slippage are each increased by 5 basis points (within the simulator limits), better net return than the champion, and drawdown no higher than the configured limit or the champion plus one percentage point. Confirmation records the exact version and comparison. Rollback restores the previous version or the technical selection and is logged.

**Settings → Signal mode** defaults to Technical. Hybrid is opt-in and uses the promoted model for each asset and interval. Without an eligible model it holds entries and retains technical exits. Protective exits continue through the independent risk engine. No model is activated automatically.

### Pooled model experiment

**Research → Pooled model validation** reads the latest matching local validation report without opening the holdout or switching the bot. Version 2 adds round-trip cost relative to ATR, position in the 24-hour range, closing pressure and six-hour return relative to BTC. The pooled study tests hourly technical BUY signals independently of the 15m/1h Live Scan. Expand small samples to inspect candidates with fewer than 30 closed trades.

The comparison compounds equal-weight hourly log returns across three validation folds. Net returns include marked open positions. The expectancy interval only uses closed trades, resampling UTC entry days together. Qualification also requires at least 30 closes across 10 days, a positive 95% lower expectancy bound and positive closed P&L under stress. The table shows the worst single asset/fold drawdown. A dash indicates an unavailable or inapplicable statistic.

From the repository root, use the project virtual environment. The dates below reproduce the documented study. The download ends at the start of the last UTC date and stores only closed public Binance candles. Choose a new output filename if the file already exists.

    python -m pip install -c requirements.lock -r requirements-experiment.txt
    python -m server.research_history --start 2025-12-01 --end 2026-11-25 --output data/ml-binance-2026.json
    python -m server.model_experiment data/ml-binance-2026.json --holdout-start 2026-10-01

The CPU-only experiment pools aligned hourly BTC, ETH and SOL samples. It learns which technical BUY signals to accept using a protective-stop, target and three-bar time limit. It removes modeled outcomes within 10 basis points of zero. Features use returns, relative price and volume, volatility, market regime, current closed BTC momentum and UTC time. The simulator uses the next eligible open, a stop-first intrabar rule and modeled costs. In the study, the time limit applies to both the pooled models and their matching technical baseline.

Three forward validation folds compare regularized logistic regression, shallow LightGBM with early stopping, their probability average, and the legacy filter. Training, early stopping, and calibration use disjoint time windows with a purge covering the full label path. Validation reports include per-asset and regime scores, drawdown, and sensitivity to adding 5 basis points each to fee and slippage. The paired comparison resamples synchronized 24-hour blocks and adjusts the selection threshold for attempted comparisons recorded in `data/ml-study/attempts.jsonl`.

If a candidate qualifies, repeat the last command with `--reveal` to evaluate that frozen candidate once. The study refuses to open a window that overlaps one already opened in the local ledger. Keep the ledger with the local reports. The pooled candidates are research-only. The dashboard's existing single-asset trainer and the paper bot use their separate versioned workflow.

### Strategy diagnostics before training

Use the same hourly history and reserved boundary to run the exit and entry audits. The entry audit is the follow-up when neither exit rule qualifies. Save each audit to a new local file.

    python -m server.strategy_audit data/ml-binance-2026.json --holdout-start 2026-10-01 --phase exits --output data/ml-study/exit-audit.json
    python -m server.strategy_audit data/ml-binance-2026.json --holdout-start 2026-10-01 --phase entries --output data/ml-study/entry-audit.json
    python -m server.strategy_audit data/ml-binance-2026.json --holdout-start 2026-10-01 --phase efficiency --output data/ml-study/efficiency-audit.json

The exit audit compares the existing rules with 3- and 6-bar holding limits, including a separate replay of matching completed baseline entries. The entry audit holds the existing exit rules constant and tests trend, low volatility, and both filters together. Reports separate closed-trade gross P&L, fees, spread/slippage and net P&L by asset, exit reason and regime at the entry signal. Portfolio return also includes open positions marked at the end of each fold. The reports use the grouped hourly return measure from the model study and the same higher-cost scenario. The reserved holdout rows do not enter the audit.

The efficiency audit extends the trend filter with three fixed candidates. It tests a 12-hour interval between accepted BUY signals, an ATR-to-price threshold of twice the modeled round-trip costs, and both together. Each candidate uses the same signals at normal and higher execution costs, preserving technical exits. The audit checks whether candidates beat both the original rules and the trend filter.

### Prospective strategy shadow study

Run from the repository root in the project virtual environment. It uses the base dependencies.

    python -m server.strategy_forward run
    python -m server.strategy_forward status

Run the second command in another terminal. One public Binance WebSocket supplies the original technical rules, the locked trend/cooldown/ATR candidate, and the candidate with 5 bps extra fee and 5 bps extra slippage. Each arm has its own simulated cash and ledger in `data/strategy-forward/`. The study observes new WebSocket-confirmed hourly closes after startup. Historical candles only warm up the indicators. Existing study directories resume with the original protocol, cash and positions. Pending simulated orders are cancelled on disconnect or restart.

The status report separates spread, midpoint movement after submission, fill slippage, and fees using bid/ask captured at submission and at every eligible fill. Amounts are USDT. Stale quotes suppress current returns. The first scheduled check with fresh quotes and at least 30 completed candidate positions freezes one decision snapshot. A positive lower 95% block-bootstrap expectancy bound, a higher net return than the original, a positive stressed return and a drawdown within the limits are required to proceed with research. The runner has its own process and does not use the main paper account, historical holdout or any broker endpoint.

## Run checks

**Windows**

    .\.venv\Scripts\python.exe -m pip install -c requirements.lock -r requirements-dev.txt -r requirements-ml.txt
    .\.venv\Scripts\python.exe -m pytest -q

**macOS and Linux**

    .venv/bin/python -m pip install -c requirements.lock -r requirements-dev.txt -r requirements-ml.txt
    .venv/bin/python -m pytest -q

**Frontend type check and production build**

    cd web
    npm ci
    npm run build

The offline backend tests use isolated temporary databases and fixture messages. To run the Binance production smoke test separately, set `PAPER_LIVE_SMOKE=1` and run `python -m pytest tests/live/test_binance.py -q` in the virtual environment. The optional IEX smoke requires `PAPER_LIVE_IEX=1`, authorized credentials in the test process environment, and an open IEX session.

See the [health status](http://127.0.0.1:8765/api/health) and [local API schema](http://127.0.0.1:8765/openapi.json). The server binds to loopback and takes an OS lock for each database. See [ARCHITECTURE.md](ARCHITECTURE.md) for storage and process boundaries.

### Shadow watchdog

Use the project virtual environment and run **one** of the standalone collector or `python -m server.forward_watch watch`. The watchdog owns only the three simulated study accounts. It restarts crashes with 10–300 second backoff and replaces its own worker after 60 seconds without a heartbeat. Binance handles feed retries separately. Access denial, a conflicting owner or a protocol mismatch stops the run. Review local logs in `data/strategy-forward/`. Use `python -m server.forward_watch pause` to stop and suppress sign-in runs, then `python -m server.forward_watch resume` to run again. On Windows use `.\shadow-startup.ps1 Install` or `.\shadow-startup.ps1 Uninstall` to enable or remove the current user's sign-in shortcut. It starts only the watchdog. On macOS/Linux run watch from the project directory or your user login manager.

A sleeping or powered-off computer cannot enforce stops. Pending orders are cancelled on restart. Open positions resume protection on fresh quotes only. A gap over five seconds between collector heartbeats is recorded. Returns may include exits across gaps. Review those separately before interpreting the checkpoint.

### Shadow study dashboard

Open **Shadow study** to view the collector heartbeat, per-symbol quote times, gaps, trial positions and last exit, and compare returns and costs across the three accounts. The read-only local endpoint `GET /api/strategy-forward` refreshes every two seconds in this tab. Other tabs check for warnings every 15 seconds. Alerts appear inside the app only. Stale quotes hide current returns. The trade count includes trades spanning heartbeat gaps, marked separately. The dashboard never promotes a strategy. Emergency stop controls the main account only. Use the watchdog pause command to stop supervised collection.

### Live Desk and Journal

Live Desk opens with up to 100 recent closed candles. Fit chart shows all loaded history. Switch between 5m, 15m, 1h, 4h and 1d. The shortest two frames group complete UTC buckets from the local 1m history. Missing minutes break continuity. Wilder RSI and ATR require 15 bars, support and resistance use 20-bar lows and highs, and direction compares the close and 20/50 EMAs after 50 bars. Dashes mean insufficient data. Chart times use UTC and the bar label uses local time. The live bid is separate. No broker connection, DXY feed, news feed or XAU/USD quote is added.

Open Simulation to use the existing paper engine. Chart controls never alter bot rules. Journal stores plain text in the current SQLite account database and displays the latest 200 notes. No additional subscription or hosted service is required. Test the chart calculations on Node 22.14 from web with `node --experimental-strip-types --test technical.test.mjs`.

### Setup watch

Live Desk shows a read-only Binance scanner below the chart. Its 15m and 1h controls are independent of the bot. It needs a fresh bid/ask, limits, account data and 15 consecutive closed bars ending at the last boundary. Pin a scenario in this browser until the next close, project it on the chart or save a snapshot to the SQLite journal. The watch queue contains no orders. SELL describes a hypothetical downside move only. There is no short execution.

Zone 2 uses the 15-bar low/high and zone 1 moves half a Wilder ATR(14) inward. One ATR defines 1R, rounded to tick size. Targets are 1R and 2R before costs. Points count proximity within 0.25 ATR (30), RSI at most 45 for BUY or at least 55 for SELL (20), matching candle direction (20), TP1 covering costs (15) and TP1 inside the range (15). All checks and a non-breached stop are required for technical confirmation. These rules are unvalidated and do not measure win probability or affect the hourly strategy.

BUY sizing uses allocation, available funds, exposure, risk per trade and venue limits. Each estimate assumes a separate scenario. Estimated loss includes fees, slippage and the larger of observed and configured spread. Gaps can cause larger losses. The scanner does not replace the execution risk checks. While Live Desk is open the local server checks the [Federal Reserve monetary policy RSS](https://www.federalreserve.gov/feeds/press_monetary.xml) on demand with an hourly cache. It only displays headlines with publication times and links. No social login, paid API or news scoring is used.

### Macro & Journal
Open Macro & Journal for the [Fed meeting calendar](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm), monetary policy headlines, [BLS public data](https://www.bls.gov/developers/api_signature.htm) and aligned 48-hour log-return correlations. The meeting alert uses Eastern dates, with no inferred announcement time. The last five seasonally adjusted observations show monthly changes in payrolls (thousands), CPI and core CPI (percent) plus the unemployment rate. Official data may be revised. No consensus forecasts are inferred. SQLite caches each source for six hours. The BLS calendar is unavailable. Copy TSV exports the latest 200 notes to the clipboard.

### Terminal and prospective setup study

Live Desk lets you compare timeframes, inspect support and resistance, previous UTC day levels, sweeps, gaps and AB=CD patterns, and overlay watched or logged levels. Simulation & analytics → Paper bot contains the main simulator controls. Use the analytics table to filter by timeframe, review blocked or rejected ideas and plot a recorded setup. Trend aligned selects a subset using hourly EMA and ADX. Technical scores are rule checks, with no calibrated win probability.

With live data enabled the server tracks 15m and 1h zones even with the browser closed or paper bot paused. WAIT means a recorded zone still needs a subsequent closed 5m engulfing candle near it. READY awaits a distinct eligible Binance bid/ask after simulated latency. Entry also depends on available size, costs and price drift. At +1R the study moves the stop toward cost-adjusted break-even and releases risk budget. Gaps can still cause losses. Exits use the stop, 2R or eight hours. TP3 is a visual reference. A restart, emergency halt or feed gap over five seconds cancels unfinished observations without booking a result.

The two research views sum independent hypothetical outcomes against 1,000 USDT, separate from cash and positions. Each idea risks up to the configured percentage capped at 5%, with nominal size capped at 1,000 USDT. Uncapped includes ideas blocked by Managed's 25% total and 15% directional risk limits or ban on opposing positions. SELL models downside only. Statistics use up to 2,000 recent records. Drawdown uses closed results, win rate excludes flat outcomes and marked equity estimates open moves before costs. Waiting plans do not count as wins or losses.

### Measuring setup accuracy

Open **Simulation → Accuracy** and select asset, timeframe and side. The local server freezes the five Live Scan checks once per new zone at creation, before the 5m confirmation. SQLite keeps the score, quote time, bid/ask, ATR, RSI and estimated costs. Scores on the live chart can change. Older records without an initial score stay excluded, even after restart. The same zone is never rescored within its original candle.

The report covers all scored Uncapped observations in the local database. Counts include waiting, rejected and cancelled plans. Only closed simulations enter the financial results. Wins and losses use net USDT after bid/ask spread, simulated slippage and fees. Profit factor divides gross winning P&L by absolute losing P&L and stays blank without losses. Win rate excludes ties. The 95% interval for average net P&L uses 2,000 bootstrap resamples of UTC entry days, starting at 30 closes across at least 10 days per group. Overlapping setups and selection by confirmation limit interpretation. This measures the confirmed subset, not the probability that any displayed score wins.

See **Simulation & analytics → All** for individual scores and gap details. Re-reading a quote never refreshes its timestamp. An interruption can cancel several plans at once. The gap counts refer to affected plans. Missing history is never reconstructed using later prices.

### Binance liquidity and order flow

On Live Desk, depth is the USDT notional of the ten closest verified prices on each side. Imbalance is 100 × (bid depth − ask depth) / (bid depth + ask depth). Resting orders can disappear. Spread is relative to the midpoint in basis points. Volume delta uses the last closed UTC minute from the [Binance Spot stream](https://github.com/binance/binance-spot-api-docs/blob/master/web-socket-streams.md). Taker buys are Q, sells are q − Q, and delta is 2Q − q in USDT. A missing update stays unavailable. No trades are inferred from changes in depth.

Simulation & analytics saves these readings once per new setup. Look at the right end of the table. No backfill, scoring change or order action occurs. The worker refreshes a thinning depth snapshot in the background with a per-symbol cooldown. Only sequenced, timestamped WebSocket changes can publish a quote. Invalid or stale feeds can still interrupt observations. The connection rotates before the venue's 24-hour limit.

### Futures context and flow comparison

Live Desk samples Binance USDⓈ-M public [market data](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Open-Interest) in a background loop with a 60-second pause. Funding uses lastFundingRate multiplied by 100. Open interest is in base units. Each timestamp is shown separately. Samples older than 15 seconds on receipt are rejected and displayed samples expire after 90 seconds. Access denial stops this feed for the session. Neither endpoint supplies execution prices.

The flow alert compares the absolute last closed minute delta with the mean and population standard deviation of the prior 30 contiguous closed minutes. An alert requires at least three standard deviations above the mean. The sign identifies buying or selling. Gaps and restarts reset the window. The Fed alert uses the Eastern day before and days of a scheduled meeting, or the first two hours following a monetary policy RSS publication. The RSS cache may lag up to an hour. It does not cover all economic events. Macro & Journal shows a 48-hour correlation matrix for BTC, ETH and SOL.

Simulation → Accuracy compares all plans with both initial readings against the subset where book imbalance and volume delta both agree with the side. Zero does not qualify. These groups overlap and only closed results enter win rates. This comparison does not establish a causal benefit. Futures, Fed and anomaly data are stored with new observations when available. They do not change entries, scores or risk controls.

### Understanding the paper trade plan

Live Desk shows the hourly paper plan below the chart. The same plan appears in Simulation → Paper bot. A sell signal with no position means WAIT. A BUY preview uses the paper ledger's available funds, risk limits, venue sizing and ask plus simulated slippage. It does not submit an order. Automated buys need a new live hourly close, a running bot and automation enabled. HOLD and SELL refer to existing positions only. The stop estimate uses the tighter of the fixed and trailing stops. Net estimates assume the full quantity exits at the trigger bid after slippage and fees. Gaps, latency and partial fills may change the result.

Check marks describe the technical buy rules. Four-hour trend, current order flow and Fed alerts are context only. Comparable entries come from the local paper ledger and require the same symbol, hourly strategy, mode, model version and market regime at entry. The bot order must match a recorded accepted decision. Partial fills count once after a full exit. Manual, mixed or unmatched trades and Live Scan scenarios are excluded. Historical sizing and exit settings can differ. The 95% interval resamples UTC entry days and needs 30 closed trips over at least 10 days. It describes historical mean net profit per trip, without estimating the next trade's win probability.

### Strategy leaderboard

Open **Simulation → Strategy leaderboard**. The live backend starts this experiment automatically. Closing the browser or pausing the main bot leaves it running. Keep the backend, computer and connection on. Emergency stop suspends this instance's league, cancels outstanding league orders and preserves positions. No fills or signals are reconstructed during downtime. On restart outstanding orders are cancelled and existing holdings resume with fresh quotes.

Eight independent local SQLite accounts in `<database>.league/` copy the same USDT capital, costs, latency and sizing limits at first initialization. Later changes to the main account do not change this experiment. Each account simulates the same BTC, ETH and SOL market independently. The league shares the desk's Binance Spot feed and never writes to the main order ledger. New entries and rankings require all three feeds to be fresh. Existing positions can still receive protective exits when their own quote is eligible. The worker samples latest quotes every 250 ms and records bid/ask evidence at submission and fill. Gaps, fees, partial fills and expired remainders can affect returns.

| Portfolio | Rules |
| --- | --- |
| A | Regime-switching technical baseline |
| B / C / D | Trend following, mean reversion and momentum |
| E / F | A with a positive ten-level imbalance or positive closed-minute delta respectively, applied to entries only. Missing readings suppress buys. |
| G | A with the active hybrid filter. Requires promoted hourly models on all three assets. |
| H | Passive benchmark. Attempts an initial purchase in each asset within normal sizing limits, keeps unallocated cash and holds without stops or rebalancing. Unfilled entries with no position may retry in a later hour. |

A–G act only on new live hourly closes within 30 seconds. Select a portfolio for closed round trips by entry regime and cumulative execution costs. Equity is cash plus remaining positions marked at bid before future exit costs. Rank uses net return percentage minus maximum observed drawdown percentage. Ties use the fraction of profitable UTC days among days with fully closed positions. The table needs two eligible portfolios that have traded. Ranks are provisional, especially when a model joins late, exposure differs, or samples are small. This research never promotes a model or changes the main bot.

## Loss analysis

Open **Simulation → Loss analysis**. Select A–H for simulated fills from the local league. Partial fills count together once the position closes. The report excludes open positions and separates fees and execution friction from gross midpoint P&L. Group results by asset, exit trigger, entry regime, Bangkok entry time or holding period (under 1 hour, 1 to under 6, 6 or more). These groups overlap across views and cannot establish causation.

For historical validation, use the BTC/ETH/SOL hourly export at `data/ml-binance-2026.json` described above. From the repository root with the environment active, run `python -m server.loss_audit` once. It records six additional trials, uses three chronological validation windows before 2026-10-01 UTC, leaves the final holdout sealed and refuses to overwrite `data/ml-study/loss-audit.json`. Keep the ledger and report local.

Select a rule to see closed USDT totals summed across independent assets and windows. Comparison percentages compound equally weighted hourly log returns including open marks. Drawdown is the worst single asset/window. Stress adds 5 basis points each to fees and slippage. The lower bound uses a trial-adjusted 24-hour block bootstrap against the baseline. The report never changes trading rules.

## Phase 9 entry filter

In **Simulation → Loss analysis**, select **Phase 9 · Entry filter** in Report source. This one-time local study uses the Phase 8 hourly export, starting 2025-12-01. To create a missing report, run these commands from the repository root with Python activated. Skip the first command if the forward export already exists.

```sh
python -m server.research_history --start 2026-11-25 --end 2026-12-21 --output data/phase9-forward.json
python -m server.entry_audit
```

The simulator pools closed Phase 8 trades across BTC, ETH and SOL before October 2026. It groups them by signal ADX (below 25, 25 to below 35, 35 or higher). Each group needs 30 closes and positive mean net return on entry outlay at both standard costs and with an extra 5 bps each for fees and slippage. This historical estimate filters Phase 8 BUY signals only. The 12-hour spacing is applied before filtering. No group may qualify.

The separate Binance export has 200 warm-up hours then 424 evaluation hours through December 20 UTC. The original October–November holdout remains separate. Returns include open marks and use equal-weight hourly log returns. Drawdown shows the worst asset. Review requires 30 closes, positive return, a positive lower 95% bootstrap bound on mean closed P&L and a positive trial-adjusted excess lower bound against Phase 8 under both cost assumptions. Zero trades give no evidence of accuracy. No automatic activation. The local ledger reserves the window once. Keep `data/ml-study/phase9-entry-filter.json` and the ledger together.

## Phase 10 regime strategies

Open **Simulation → Loss analysis → Report source → Phase 10 · Regime strategies**. Switch between standard and higher costs to inspect each 90-day result and closed trade count. If the report is missing, run from the repository root with the virtual environment active. Skip the download if the file exists.

```sh
python -m server.research_history --start 2023-12-02 --end 2025-12-01 --output data/phase10-binance.json
python -m server.regime_audit
```

This earlier historical study uses 730 days of closed hourly BTC, ETH and SOL candles. The first 190 days precede six consecutive 90-day tests. Each test starts in cash. The ATR/close ceiling is the lesser of 4% and each asset’s expanding 90th percentile, excluding 200 warm-up hours and the 24 hours before each test. Entries retain the Phase 8 minimum range of twice round-trip costs and 12-hour spacing. Indicators use closed candles. Orders use the next eligible open after simulated latency.

- ADX at least 25 with EMA50 above EMA200 tests a close above the previous 24 highs with MACD above its signal. Sell below EMA20.
- ADX at least 25 with EMA50 below EMA200 tests buying a rising close when RSI recovers through 30. Sell at EMA20 or if RSI falls below 30. No shorting.
- Otherwise test a return inside the lower Bollinger band with RSI below 45. Sell at the middle band.

Each rule runs independently with protective exits and sells on leaving its regime. The Phase 8 reference runs across all regimes. Compare complete strategies, never sum their returns. Returns compound equal-weight hourly log changes including open marks. Drawdown is the worst asset/window. Review requires 30 closed trades, positive return, a positive lower 95% block bootstrap bound on mean closed P&L and positive excess lower bound vs Phase 8 (20,000 synchronized 24-hour block resamples adjusted for cumulative trials and both scenarios). All checks must pass at standard costs and with fees and slippage each raised 5 bps. The ledger reserves the window once. The local report at `data/ml-study/phase10-regimes.json` cannot activate the bot.

## Phase 11 multiple timeframes

Open **Simulation → Loss analysis → Report source → Phase 11 · Multiple timeframes**. Switch costs to compare both holding limits. For a missing report run once from the project root in the active Python environment. Skip the download if the file exists.

```sh
python -m server.research_history --start 2023-03-26 --end 2023-12-02 --timeframe 15m --output data/phase11-binance.json
python -m server.timeframe_audit
```

This isolated historical study validates continuous closed BTC, ETH and SOL candles and builds complete UTC bars. The higher timeframes become available at their close. The 15-minute export adds no live subscriptions. After 71 days of preparation, six consecutive 30-day windows start independently in cash.

- Daily EMA20 and close must exceed EMA50.
- Use the last 20 completed 4h lows and highs for support and resistance. Price must be above support, at most one ATR above 4h EMA20 and have room to resistance exceeding twice estimated round-trip costs.
- Hourly MACD must exceed its signal and RSI must exceed 50.
- A 15m close crossing above EMA20 triggers entry only when two ATR fit inside the 2% stop. Fill at the first eligible open after simulated latency. Exit on daily trend failure, support break, resistance touch at close, protective stops, take profit or the 4h/24h cap.

Compare with hourly Phase 8 and buying and holding separately in each window. Passive invests nearly 100% per asset, active up to 10% per trade. Open positions are marked at the final close without a sale, so passive has zero closed rounds. Mean holding time uses closed rounds and candle timestamps. Costs include fees, spread and slippage, averaged over assets then summed over windows in USDT. Returns compound equal-weight hourly log changes. Worst drawdown is per asset and window. Phase 10 statistical gates apply against Phase 8 at both cost levels. The ledger reserves the window and the report stays in `data/ml-study/phase11-timeframes.json`. No changes to live paper execution.

## Phase 12 portfolio allocation

Open **Simulation → Loss analysis → Report source → Phase 12 · Portfolio allocation**. For a missing report, run once from the project root in the active Python environment. Skip the download if the export exists.

```sh
python -m server.research_history --start 2022-01-01 --end 2023-03-24 --output data/phase12-binance.json
python -m server.allocation_audit
```

This offline test uses six independent 60-day windows starting with 10,000 USDT each. A closed UTC daily BTC close above EMA10 above EMA30 targets 50% invested. The reverse targets cash only. Other days target 20%. Split the invested amount equally among BTC, ETH and SOL at entry and on regime changes only. Weights drift between changes. Both portfolios trade at the next 01:00 UTC open after the daily signal and liquidate at the final scheduled hourly open. Day attribution includes the first hour before adjustment and costs. Batches count trading times, including liquidation.

Before each window, the passive portfolio selects an initial investment from 0–99% to approximate the active portfolio’s annualized hourly volatility over the preceding 45 days. It holds until liquidation. The two cost scenarios share this weight. Actual volatility may diverge. Higher costs add 5 bps each to fees and slippage. Returns compound across windows, costs sum in USDT, and drawdown uses the linked equity curve. Sharpe assumes zero cash yield. The excess lower bound uses 20,000 paired 24-hour block resamples adjusted for cumulative trials and both scenarios. Keep the ledger and `data/ml-study/phase12-allocation.json` local. This report never changes paper trading.

## Phase 13 sideways markets

Open **Simulation → Loss analysis → Report source → Phase 13 · Sideways markets**. For a missing report, run once from the project root in the active environment. Skip the first command if the export exists.

```sh
python -m server.research_history --start 2020-11-01 --end 2022-01-01 --timeframe 4h --output data/phase13-binance.json
python -m server.sideways_audit
```

The hourly export had gaps. This study uses complete Binance 4h BTC, ETH and SOL bars and reruns Phase 12 on the same grid. After 66 preparation days, six independent 60-day windows start with 10,000 USDT each. Daily BTC signals use completed UTC days. Allocation changes execute at 04:00 UTC, with liquidation at the last scheduled open. Sideways results include the first four hours and costs even when targeting cash.

- Cash sets sideways exposure to zero.
- Spacing requires two consecutive daily regime readings and at least three days between increases. Reductions remain immediate at the scheduled rebalance.
- Breakout requires a daily close above the prior 20-day high, volume at least the prior 20-day average and true range at least its prior 14-day average. The following close must stay above that high. Until confirmed, keep the previous target instead of increasing to 50%. During an uptrend a close back at or below the original level triggers cash.
- Combined applies all three filters.

The retrospective failure count covers breakout days with three subsequent closes available. Any of those closes at or below the original high counts as a failure. Confirmation already excludes first-day failures. These overlapping events cannot establish improved accuracy by themselves. Outcomes never feed orders. Compare returns compounded across windows, costs summed in USDT and the trial-adjusted paired 24-hour bootstrap lower bound vs the rerun baseline. Stress adds 5 bps each to fees and slippage. The local ledger prevents reuse. The report at `data/ml-study/phase13-sideways.json` never changes the paper bot.

## Phase 14 strategy resilience

Open **Simulation → Loss analysis → Report source → Phase 14 · Strategy resilience**. Historical replay reuses previously studied periods. Live forward test shows the separate A–H paper league. None of these portfolios runs Phase 12. Live results never enter this study. To generate a missing local report, activate Python at the project root and skip any downloads already present.
```sh
python -m server.research_history --start 2020-11-01 --end 2022-01-01 --timeframe 4h --output data/phase13-binance.json
python -m server.research_history --start 2022-01-01 --end 2024-01-01 --timeframe 4h --output data/phase14-2022-01-01.json
python -m server.research_history --start 2024-01-01 --end 2025-01-01 --timeframe 4h --output data/phase14-2024-01-01.json
python -m server.research_history --start 2025-01-01 --end 2026-10-01 --timeframe 4h --output data/phase14-2025-01-01.json
python -m server.resilience_audit
```

The 4h replay covers January 2021 through September 2026 UTC after two warm-up months. Phase 12 uses the prior daily BTC close and EMA10/30 to target 50%, 20% or cash, adjusting at 04:00 UTC on changes. Each full year has six equal-length windows rounded to days, with five for partial 2026. Each portfolio resets to 10,000 USDT per window and liquidates at the final scheduled open. Passive exposure targets active volatility over the prior 30 days. Actual risks differ. Returns compound across windows. Costs and per-asset net cash flows sum across fixed-capital windows. Exclusion runs redistribute the invested portion equally between two assets and retain the BTC signal. Regime returns group the original daily signal dates. Stress adds five basis points each to fees and slippage.

Monte Carlo draws 10,000 one-year paths by resampling contiguous seven-day blocks of actual net portfolio returns with replacement, truncating to 365 days. Drawdowns include every 4h mark and initial capital. P5, P50 and P95 are simulated percentiles. Long crises, unfamiliar regimes and selection bias may undermine these estimates. This replay does not establish future probabilities or trigger promotion. The trial ledger and local report `data/ml-study/phase14-resilience.json` stay outside Git.

## Phase 15 live 90-day paper comparison

### Automatic data recovery

The backend checks completed minute slots at startup and about once per minute, including after Windows sign-in with the shortcut enabled. No browser is required. See **Automatic data recovery** on the Phase 15 page. Live coverage is the share of elapsed minute slots with a recorded portfolio valuation. A brief interruption inside a recorded minute may be invisible. After fresh observations resume, missing slots are checked against closed Binance Spot 1m candles for BTC, ETH and SOL against USDT. Only minutes with all three count as recovered. Partial history remains unavailable for the affected asset. Large gaps can take several cycles. Requests are paged, capped and retried after cooldown.

The report shows each asset's low, high and final change relative to the first missing minute's open. For a missed 01:00 UTC slot, the previous recorded allocation is compared with the target from 120 preceding BTC daily candles, with the actual decision time if recorded later. These are potential allocation changes. Historical candles cannot recreate executable quotes, trades, profits or observed days. Recovery reads the study in read-only mode and stores separate local files ending in .recovery.sqlite3 and .recovery.json. The 90-day rules and live coverage remain unchanged.

### Opening the study

Open **Simulation → Phase 15 · 90 days**. The dedicated instance uses [port 8778](http://127.0.0.1:8778/#phase15). To resume that instance after shutdown, run `.\start.ps1 -Phase15` on Windows or `sh start.sh --phase15` on macOS/Linux. Keep the entire data directory including `data/phase15.sqlite3` and `data/phase15.sqlite3.phase15/`. Each server database has its own study, league and emergency stop. Starting the default database opens a separate experiment.

The backend runs independently of browser tabs and the main bot. Leave the computer awake, online and the server running. Emergency stop on this server cancels pending study orders and suspends the comparison. Existing simulated positions remain. Only fresh, eligible production Binance Spot quotes for all three assets allow decisions or fills. Historical candles only establish the signal and initial risk match. The simulator records submission and fill quotes, respects venue sizing, latency, partial fills and risk limits, and cancels outstanding orders on restart or feed interruption. Incomplete orders are reconsidered at the next daily decision. No missed orders are backfilled.

Each arm starts with 10,000 simulated USDT. The latest eligible daily decision is taken on startup, then once per UTC day from 01:00. Phase 12 uses 120 closed BTC daily candles. Close above EMA10 above EMA30 targets 50%, the reverse holds cash and other conditions target 20%. The buy-and-hold target uses 45 prior days of 4h data to match historical volatility once, capped at 50%. Both divide investment equally across BTC, ETH and SOL. Risk limits, rounding and drift can change actual exposure. Both use allocation exits without individual price stops. No settings edits or automatic promotion during the test.

Daily, ISO weekly and monthly returns use the latest fresh bid marks recorded each minute, relative to the prior observed period or initial cash. Missing periods are skipped. Annualized volatility excludes the first and latest observed days and requires two intervening daily returns. The final bid mark freezes after at least 90 elapsed days and 90 distinct daily decisions, without simulating a sale. Review interruptions, rejected orders and incomplete periods before interpreting the comparison.

### Windows sign-in and automatic reviews

After the first dedicated launch, run `.\phase15-startup.ps1 Install` to enable the current user's Startup shortcut. Use `.\phase15-startup.ps1 Status` to inspect it or `.\phase15-startup.ps1 Uninstall` to remove it without stopping a running server. It starts the existing local environment at Windows sign-in, leaves an occupied port alone and requires the existing database files and built UI. No administrator rights, browser or extra login required. Keep the project at its installed path. Check `data/phase15-startup.log` and [Phase 15](http://127.0.0.1:8778/#phase15) if startup fails. Sleep, shutdown and sign-out interrupt observation. No retroactive forward observations.

Both Windows shortcuts launch without a terminal at sign-in. Run `.\shadow-startup.ps1 Install` and `.\phase15-startup.ps1 Install` once to upgrade older shortcuts or after changing the base Python installation. Replace `Install` with `Status` to check each shortcut. The launcher uses the base GUI interpreter with project packages from .venv. Check `data/windowless-startup.log` for launcher errors. Removing a shortcut affects future sign-ins only.

The backend reads the ledgers without changing the trial. It refreshes a separate review file every minute and reconstructs cumulative UTC daily reviews. Day 7, 14, 30, 60 and 90 reviews use the first recorded mark after both elapsed time and decision counts qualify. Trade reviews use the first 30, 50 or 100 fully closed trend positions. Multiple fills per asset form one round until flat. Only a completed sale counts. An unfilled milestone may remain pending at the original 90-day finish. The 95% block bootstrap interval for mean net USDT per closed round starts at 30 rounds.

Coverage is descriptive. Developing requires 30 rounds, 10 distinct exit dates, 14 observed decisions and two regimes. Broader requires 50 rounds, 20 exit dates, 30 decisions, all three regimes and no recorded interruptions. Daily checks flag gaps, losses, lagging passive returns, drawdown of at least 10% and weak expectancy. These checks never promote or change a strategy.

Parallel research compares the recorded targets with holding cash when the absolute EMA10/EMA30 ratio deviation from one is below 1%. It replays only complete 4h bars starting after the recorded decision, with modeled transaction costs and open positions marked at close. Results remain unavailable for incomplete history or stale decisions. These isolated estimates generate no orders and never enter the live comparison.

## Phase 16 · Six portfolios

Open [the local dashboard](http://127.0.0.1:8779/) from Simulation or directly. Start a separate process with `.\start.ps1 -Phase16` on Windows or `sh start.sh --phase16` on macOS/Linux. These launchers install the free research dependencies on first use. LightGBM on macOS may require the free OpenMP runtime. Windows users can run `.\phase16-startup.ps1 Install` after setup to launch without a console at sign-in. Use `Status` or `Uninstall` in place of `Install` to inspect or remove the shortcut. A running process continues after uninstall. Keep the whole ignored `data/phase16/` directory, including model versions, study accounts and the trial ledger. Startup diagnostics are in `data/phase16/service.log` and `data/windowless-startup.log`.

This process owns port 8779, its Binance Spot feed and its databases. Phase 15 remains on 8778. The emergency stop on 8779 freezes Phase 16 only, including protective exits. It persists until Resume. The six long-only accounts each start with 10,000 simulated USDT. BTC, ETH and SOL require eligible, timestamped live quotes. A missing quote suppresses ranking and new plans. An open position can lose more than its planned risk while offline.

| Portfolio | Closed charts | Time exit | Initial stop and trail |
|---|---|---|---|
| A Scalping | 1m / 5m | 15 min | 0.45% |
| B Day trading | 5m / 15m | 1 h | 0.7% |
| C Intraday | 15m / 1h | 8 h | 1.2% |
| D Swing | 1h / 4h | 72 h | 2% |
| E Position | 4h / 1D | 21 days | 4% |
| F Buy and hold | 1D | None | No individual exits |

A–E check the most recent closed boundary on startup and once per new bar. A score counts six conditions covering trend, EMA position, momentum, RSI, volume and broader direction. Negative fresh depth imbalance vetoes A/B entries when available. An entry needs at least five conditions, a positive higher trend, price above EMA20 and RSI at most 75. SELL closes holdings only. Positions can exit early. TP2 at 2R is executable in the simulator. TP1 and TP3 are references. The initial risk amount excludes fees and gaps. Entries use the existing risk engine, 15% allocation cap per asset, 0.75% risk budget, 10 bps fee, 3 bps slippage, actual quoted spread and 250 ms latency. Price levels are displayed for orders or positions. HOLD while flat has no entry price.

Ranking uses marked net profit. PF divides realized gains by absolute losses and stays blank without losses. Drawdown uses minute marks. Sharpe uses consecutive observed UTC day-end marks, zero risk-free rate and annualization by √365 after seven returns. Confidence intervals use a block bootstrap after 30 full exits. Checkpoints freeze at the first available mark after 7/14/30/60/90 days or 30/50/100/200 full exits. Minute coverage counts recorded slots. A long gap can bias all metrics.

The history panel compares 08:00 and noon Bangkok on matched days using the same previous 120 daily BTC closes and the Phase 12 target weights. Rebalance on weight changes using hourly opens and modeled costs. This replay cannot reconstruct the order book. On resumption, the service also requests missing closed minute bars, estimates price changes on holdings and counts possible technical buy setups before depth and account checks. Long gaps and insufficient history can leave estimates unavailable. Historical bars never create live paper fills.

### Phase 16 research protocol

A–E train separately on 6,000 closed Binance bars per asset. F is passive. Logistic regression, shallow LightGBM and their calibrated average compete at three thresholds. The first 3,000 timestamps train including train-only scaling. The next 600 stop boosting, 600 calibrate, then validation and reserved test windows choose and evaluate a frozen candidate. The windows are 800/1,000 bars for A-C, 1,460/1,460 for D and 2,540/2,540 for E. Each boundary excludes the holding horizon plus one bar. Labels enter at the next open, use stop-first barriers and trailing protection, and exclude near-zero training examples. These are research outcomes, independent of the rules-based portfolios. The benchmark tries GPU LightGBM only if supported and uses it only if faster.

The worker checks every five minutes for a full test window of new bars before reserving another non-overlapping test window per style. It keeps previous versions and monitors the latest two prospectively with a delayed next-open proxy. Brier is mean squared probability error. Drift is the largest absolute standardized mean shift over up to 100 recent cross-asset observations after 30 boundaries. Research qualification requires positive bootstrap expectancy and a trial-adjusted lower bound against taking every sampled entry, positive expectancy after 20 extra basis points, 30 trades and 15 synchronized non-overlapping time samples. The first pilot windows were too short to qualify D or E. Their results remain descriptive until there is a full, unseen longer test window. No original test is reopened. No automatic model promotion or profit guarantee.

## Phase 17 · Entry filter research

Open [Model research](http://127.0.0.1:8780/) from Simulation or Phase 16. Run `.\start.ps1 -Phase17` on Windows or `sh start.sh --phase17` on macOS/Linux. For background startup at Windows sign-in, use `.\phase17-startup.ps1 Install`. Use `Status` or `Uninstall` to inspect or remove the shortcut. Removal leaves running processes alone. See `data/phase17/service.log`.

The dashboard only reads reports and samples fresh spread and depth imbalance from portfolio A on port 8779 every ten seconds. It never starts training or places orders. Expired and unavailable quotes are skipped. Historical models use taker volume and exclude order book depth.

For offline experiments use Python 3.12 in a separate virtual environment at the project root. First download requires internet. LightGBM may require OpenMP on macOS. GPU training is optional and only selected after a faster benchmark.

```sh
python -m pip install -r requirements-meta.txt -c requirements.lock
python -m server.meta_history
python -m server.meta_dataset
python -m server.meta_study
```

Keep all of `data/phase17/` together, especially the manifest, event database, hardware timings, selections, sealed.sqlite3 and reports. A local isolated package directory `data/phase17/packages` takes precedence when present. No data or trained weights are distributed. Model weights are transient. The dashboard displays the frozen research evidence.

- The downloader checks [Binance monthly Spot archives](https://github.com/binance/binance-public-data) against SHA-256 checksums and handles millisecond and microsecond timestamps. Resume after a permitted retry. The last 60 complete UTC months use 24 months of hourly bars then 12 months each of 15m, 5m and 1m. Complete buckets yield 1/2/3/5/5/5 years of 1m/5m/15m/1h/4h/1D respectively, subject to gaps. Incomplete intervals are excluded.
- Phase 16 technical proposals precede depth and account checks. Entries use the next open with simulated spread, fees and slippage. Reversals exit on the next open. Stops take priority on ambiguous bars. Same-asset entries stay locked through the actual exit. ATR stops, zone targets and staged exits are development comparisons. OHLC cannot reproduce latency, capacity or intrabar paths.
- Three expanding validation folds separate training, early stopping and calibration by time. Purge covers a holding horizon plus one bar. Scaling uses training data only. Logistic regression, LightGBM, Random Forest, XGBoost, CatBoost and the probability average each try calibration quantiles 50/75/90. Validation ranks sample sufficiency, positive folds and stressed performance. Even a failed leader is evaluated once for diagnosis. No promotion follows.
- The last approximately 20% is reserved once per style. D and E have fixed cutoffs before November and July 2026 respectively to avoid same-style Phase 16 pilot holdouts. Overlapping tests stay locked. Related market periods may appear in earlier experiments. Accuracy at 50% is compared to always predicting no profit. Brier measures probability error. Win rate counts accepted trades only.
- Gates include 100 trades, PF above 1.3, Sharpe above 1, drawdown under 10%, positive 95% lower expectancy, positive stressed total, improved Brier and a positive trial-adjusted edge. Require two green validation folds and positive combined stress. Use 10,000 block samples with at least 90 comparisons and a resolution guard after 250. Totals and drawdown use closed trades against a fixed reference budget, up to 15% per trade. Losses may exceed 100%. Sharpe annualizes daily realized P&L including idle days using √365. Stress adds five basis points each to fees and slippage per side. These diagnostics cannot establish future profitability.

## Phase 18 strategy lab

After normal setup, run these once with the project virtual environment active, from the repository root. Keep data/phase18 local. Allow space for the Binance monthly downloads and SQLite files. No keys, paid services or GPU are required.

```sh
python -m server.edge_history
python -m server.edge_audit
python -m server.edge_study
```

Open [the strategy lab](http://127.0.0.1:8781/) after starting `./start.sh --phase18` on macOS/Linux or `.\start.ps1 -Phase18` on Windows. For hidden Windows sign-in use `.\phase18-startup.ps1 Install`, with Status or Uninstall to inspect or disable future launches. Only run one copy. Closing the browser leaves collection active. Check data/phase18/service.log if offline. The emergency control freezes only these simulators and cancels pending orders without liquidating holdings.

- BTC, ETH and SOL Spot USDT use verified monthly candles ending before August 2025 UTC and the protected Phase 17 test. The first 75% provides a baseline audit and three chronological evaluation blocks, starting flat with horizon purges. Each of 12 rules across 5 intervals compares 2 windows and 3 exits. Prefer 30+ development trades, positive aggregate stressed returns and at least two positive stressed blocks, then rank on summed stress. All 60 representatives are reported, including invalid selections. Never remove the seal or rerun the final quarter to tune parameters. A seal without results means interrupted confirmation. Preserve it and use new future evidence.
- Historical next-open entries model 10 bps fee and 5 bps friction each side. Stress adds 5 bps to each per side. Noon to midnight Bangkok approximates availability at bar opens and skips offline exits. Three equal independent sleeves compound by symbol. Sharpe uses daily realized returns including idle days, annualized by √365. DD bounds modeled losses using summed sleeve drawdowns. PF uses realized profits/losses and requires observed losses. The simulation cannot reconstruct intrabar paths or historical depth.
- Require valid development, 100+ confirmation trades, positive average trade, net and stress, PF > 1.3, Sharpe > 1, DD < 10%, positive lower 95% expectancy bound and positive one-sided 5%/360 bound. The 10,000 circular week resamples use actual outcomes. Extreme tail resolution is limited and historical screening cannot prove future returns. These are rule tests, not new ML training.
- Only qualifying rules may start separate forward ledgers. Orders need fresh eligible Binance quotes and simulator limits. Closed REST candles supply indicators only. Ten-level depth and completed taker minutes are observational. CVD resets after a gap and total volume Z requires 30 consecutive prior minutes with nonzero variance. Missing data stays unavailable. No historical fills are added to forward results.

## Phase 19 trade diagnostics

After setup and Phase 18 history preparation, run `python -m server.research19` then `python -m server.filter19` once in the project virtual environment. Keep data/phase19 private and intact. Start with `.\start.ps1 -Phase19` or `./start.sh --phase19` and open [the diagnostics](http://127.0.0.1:8782/). Windows supports hidden sign-in with `.\phase19-startup.ps1 Install`, Status and Uninstall. Keep Phase 16 running for candles and Phase 18 for depth. No keys, broker orders, GPU or paid services are used.

- This distinct technical baseline uses trend, EMA, RSI, momentum and volume on closed candles. It evaluates only development data before the Phase 18 cut. The replay assumes next open, stop-first, trailing exit, target, reversal or timeout. Categorization prioritizes positive net, then gross gains erased by costs, then surrendered favorable movement above costs, otherwise insufficient upside. MFE and MAE exclude unseen paths in the exit bar. These classifications describe outcomes, not causal proof.
- Mean returns are per trade. Cost components apply fee, spread and slippage sequentially on the same path. Stress adds 5 bps each to fee and friction per side. Bangkok hours need 30 trades per half. BTC filtering tests positive six-bar returns before position lockout. Book agreement compares average imbalance and taker delta signs over the last 24 hours, with six snapshots per minute and 100 nonzero pairs. It is descriptive only.
- One regularized logistic filter per interval pools BTC, ETH and SOL. Only the earlier 70% of development time fits normalization and weights, with a full horizon purge. Validation selects the highest stressed mean among five thresholds with 30+ trades or abstains. Brier and 50% accuracy use all proposals. Executed replay statistics exclude overlapping positions per asset.
- First service launch pins the research digest and the next UTC day for a separate 60-day window plus one day for data arrival. After release the service reads Phase 16 closed candles once for the report. Missing coverage below 95% on any asset blocks that interval. Gaps reset warmup. Long horizons can have too few trades. Phase 18 statistical gates plus validation and baseline comparisons are diagnostic only. There is no automatic promotion. A failed or sparse study needs new evidence. Do not delete the protocol or retune on the confirmation. Historical simulations differ from the ongoing 90-day forward study.

## Phase 20 trading costs

After Phase 19 development preparation, run `python -m server.audit20` and `python -m server.gate20` in the project virtual environment. Use `.\start.ps1 -Phase20` or `./start.sh --phase20`, then open [Trading costs](http://127.0.0.1:8783/). For hidden Windows sign-in use `.\phase20-startup.ps1 Install`, Status or Uninstall. Start only one instance. Phase 18 supplies spread history. This independent local observer uses public Binance Spot data, with no credentials, subscription or order endpoints. Keep data/phase20 outside Git.

- The audit reconstructs both cash flows from historical gross moves. The paper ledger uses observed bid/ask, ticks, simulator slippage and one fee per fill. Its friction field is informational. One basis point equals 0.01%. The five replay rows use fee per side, full spread and slippage per side on identical paths. They are assumptions, including the default 10/4/3 bps. They do not represent a personal fee tier.
- A ridge regression estimates gross returns from closed-bar features. Three expanding splits start at 40%, 60% and 80% of Phase 19 development time with a full horizon gap. Entries must have positive expected returns under 15/4/8 bps before position lockout. This is exploratory replay only. It never updates portfolios or accesses protected test results.
- Rolling 24-hour observations compare 100, 1,000 and 10,000 USDT at the initial ask. After at least 250 ms, ten verified levels estimate equal-quantity buy/sell VWAP relative to the best prices. Round-trip break-even is buy VWAP divided by sell VWAP minus one. It includes spread and impact, excluding fees. Movement versus the initial ask includes latency. Depth too small on either side excludes that market sample. Passive buy counts require enough visible asks strictly below the initial bid within 30 seconds. This cannot establish queue priority, actual fills or passive profitability. Disconnects and stale sequences discard interrupted windows. Keep the backend running to collect observations. No offline reconstruction of depth. Probe summaries are retained locally for seven days.

## Phase 21 strategy comparison

With Phase 18 history and Phase 19 development data prepared, run `python -m server.study21` from the project virtual environment. Start `.\start.ps1 -Phase21` or `./start.sh --phase21`. Open [Strategy comparison](http://127.0.0.1:8784/). For hidden sign-in on Windows use `.\phase21-startup.ps1 Install`, Status or Uninstall. Start only one copy. The local report is read-only and needs no keys or paid services. Data stays in data/phase21. No orders, automatic promotion or changes to the 60-day and 90-day studies.

- Timing counts use the complete development proposals from Phase 19. Late means consecutive positive proposal bars. Immediate re-entry means buying on the candle after a sale. Groups may overlap. Replay uses common development dates per interval after warm-up. The next smaller interval resolves exits for 5m, 15m, 1h and 4h. For 1m use the native candle. The main-bar column reruns exits on the original timeframe. No interpolation. Missing paths and a common two-horizon tail are excluded.
- The original trend, EMA, RSI, momentum and volume conditions are compared with a fresh trigger, then a three-bar cooldown. Pullback requires recovery above EMA20. Retest requires the first touch and recovery of a previous 20-bar breakout level within four bars. Both require a positive closed higher trend, bullish candle, momentum and volume. Rotation follows a unique positive 24-bar leader while its trend holds. Ties or incomplete rankings prevent entry. Standard exits use a reversal, trailing stop, 2R target or timeout. Runner variants remove target and reversal, double the time cap and start a 1.5R trail with a cost floor after +1R. Entries use next open, ambiguous exits stop first.
- Compare cash and equal-weight holding at 45% and 100% exposure. Active positions use independent compounding sleeves and up to 15% of starting total per asset. No minimum order constraints in replay. Fees and friction per side are 10 and 5 bps, stressed to 15 and 10. Sharpe uses daily realized returns including idle days. DD is a conservative sum of modeled sleeve drawdowns. Consistency excludes trades spanning thirds. The screen reuses Phase 18 thresholds and 10,000 weekly block resamples with the conservative divisor 360 across 45 configurations. Extreme tails have low precision. Data has been explored before, so even a pass would require new evidence.

## Phase 22 portfolio lab

After preparing Phase 21, run `python -m server.study22` in the project environment. Start with `.\start.ps1 -Phase22` or `./start.sh --phase22` and open [Portfolio lab](http://127.0.0.1:8785/). Windows supports `.\phase22-startup.ps1 Install`, Status or Uninstall for hidden sign-in. Run only one instance. The server displays data/phase22/report.json locally without any trading, subscriptions or automated changes to the ongoing studies.

- The original hourly retest runner must reproduce Phase 21's count and return. Its trade audit excludes unknown highs inside exit candles. Time held counts full adjacent 15-minute intervals. Missed and avoided moves divide fully flat positive or negative log moves by all moves of the corresponding sign. Boundary intervals are not credited. Missing intervals never receive synthetic prices.
- Trend uses closed hourly EMA48 versus EMA200 with an ATR14 band and close above or below EMA200. At least two votes determine the market direction. Any missing vote gives unknown. The long-only trend sleeve follows each individual uptrend, exiting at the next open when it ends or at the first observed open after a gap. Confirmation adds volume at least the prior 24-bar average and a close within half an ATR above the retested level. Adaptive stops ratchet after +2%, trailing three closed-hour ATRs clipped to 1–5% of peak, with a modeled cost floor. Check the existing stop before the new high. Gaps may defeat protection.
- Three independently compounded equal starting sleeves, no rebalancing or minimum lot constraints. Standalone retests deploy 45% of each sleeve. Mix starts with 50% trend, 30% tactical and 20% idle cash. The tactical allocation uses the original or combined confirmed/adaptive rule with its full sleeve. Passive comparators invest 45%, 80% or 100%. The number of trades counts closed asset positions, including terminal liquidation.
- Net liquidation values use 10 bps fee and 5 bps friction per side, stressed to 15 and 10. Cost drag includes compounding effects. Drawdown uses available 15-minute closes, Sharpe uses daily returns including idle days. Charts sample weekly. Regime contributions compound changes classified by the last known hourly state. Confidence bounds use 10,000 paired resamples of complete seven-day blocks of log differences versus 80% holding, excluding the final incomplete week. These exploratory intervals are unadjusted for multiple comparisons. Prior selection and a shared development period prevent treating them as independent confirmation.

## Phase 23 adaptive allocation

After Phase 22 preparation, run `python -m server.study23` in the project environment. Start `.\start.ps1 -Phase23` or `./start.sh --phase23` and open [Adaptive allocation](http://127.0.0.1:8786/). Windows hidden start uses `.\phase23-startup.ps1 Install`, Status or Uninstall. Use one instance. Keep data/phase23 local. No account, paid service or trading endpoint is needed.

- The audit checks Phase 22 cash, passive and original/mixed balances. The new development sample adds 2022 using verified Phase 18 hourly bars. The continuous simulation runs January 2022 through August 30, 2024 UTC. Four-month walk-forward periods use fixed rules and trailing observations without refitting. Missing hours reset indicators. Unknown conditions target cash at the next available open. No fabricated prices or protected test returns are used.
- Two of BTC, ETH and SOL must have EMA48 above EMA200 by 1% with price above EMA200 for uptrend, symmetrically below for downtrend. Strong up also requires median weekly gain above 5%. Otherwise range. A median loss of 5% hourly or 12% daily triggers cash through a 24-hour cooldown. This cannot prevent losses before detection.
- Starting core/tactical/cash percentages are 80/15/5, 65/20/15, 25/25/50, 10/5/85 and 0/0/100 respectively. Core ranks weekly returns 3/2/1 with ties averaged. Tactical exposure is shared by recent fresh 20-hour closing breakouts still above the 20-hour average, expiring after 24 hours. Unused capital remains cash. Seven-day hourly covariance scales risk down toward 35% annualized volatility without borrowing. Rebalance at regime changes, a five percentage point deviation on any asset or two points at UTC midnight. The unbanded version rebalances hourly.
- Orders are historical calculations at the next open. Fees and friction per side are 10 and 5 bps or 15 and 10 under stress. Mark hourly at liquidation value. Turnover sums absolute buys and sells relative to equity. Paid costs are cumulative relative to starting capital. Measure capture on positive full-hold days, relative maximum drawdown reduction, daily Sharpe and positive stressed return. Monte Carlo draws 10,000 matched resamples of complete seven-day blocks. These are historical scenarios, not forecasts.
- First start pins policy code and schedules a separate 30-day indicator warm-up after existing studies, then 180 days of confirmation plus one day for late data. Keep Phase 16 collecting hourly candles. Phase 23 checks at startup and every five minutes, reading the new period only after release. Missing boundaries or less than 95% joint coverage block evaluation. A changed policy hash blocks scoring. Preserve protocol.json and confirmation.json. No automatic promotion or changes to existing portfolios.

## Phase 24 · Market scanner

After normal setup and web build run `.\start.ps1 -Phase24` on Windows or `./start.sh --phase24` on macOS/Linux. Visit http://127.0.0.1:8787/ on this computer. On Windows use `.\phase24-startup.ps1 Install`, `Status` or `Uninstall` for hidden sign-in startup. Uninstall removes the shortcut only. Run one instance. Closing the tab keeps collection running. Power off or sleep leaves gaps.

No new dependencies, login, subscriptions, broker or order routes. Uses Binance public Spot data endpoints where authorized. Blocked, stale or mismatched feeds are unavailable. Daily discovery takes up to 30 active USDT pairs by 24h quote volume (≥5M, spread ≤20 bp, best-effort exclusions for pegged, leveraged and other tokens). The top ten levels on each side are sampled once a minute with local receipt time and seven-day retention in data/phase24/depth.sqlite. Storage checks use 384 MiB for depth, 64 MiB for daily history and 512 MiB free space. Check service.log if unavailable.

Ranking requires a ticker event aged ≤5 seconds matching best prices on a depth snapshot received within 2.5 seconds. Keep the computer clock synchronized. Score combines bid share of book notional (45), tightness (25), log turnover (15) and 24h change (15). It is a heuristic without a validated profit estimate. No historical depth is inferred.

Historical research spans 2021-01-01 through 2024-08-30 UTC. A fixed 44-pair convenience panel includes inactive pairs, excludes LUNA from modeling and retains selection and delisting bias. Check daily coverage for gaps. Completed pages are cached. A 30-day median quote turnover floor of 5M applies on each signal date. Flow delta equals twice taker buy quote volume minus total quote volume. CVD resets on gaps. Seven-day pressure, momentum, log relative volume, volatility, BTC momentum and correlation feed a regularized logistic model with training-only scaling. Fit expands annually with purged boundaries and eight symbols held out. Compare scores ≥0.55 with positive momentum and all eligible observations. Each return uses the next daily open to close minus 30 or 60 bp round trip. These correlated observations are exploratory, with no portfolio sizing or real fills. Earlier experiments remain separate.

## Phase 25 · Strategy tests

Run `.\start.ps1 -Phase25` or `./start.sh --phase25` and open http://127.0.0.1:8788/ locally. The first launch needs Internet access for the free packages in requirements-phase25.txt and Binance Spot monthly archives. No keys or paid services. Windows hidden startup after setup uses `.\phase25-startup.ps1 Install` with Status and Uninstall also available. Run only one copy. Check data/phase25/service.log if unavailable. Restart after any provider cooldown. The first run caches results. To reproduce the fixed development study manually while stopped run `python -m server.lab25` in the project environment. Repeats are not independent evidence.

The July 2023 through July 2024 UTC sample checks 78 monthly ZIP files against SHA-256 and requires complete 15m coverage for BTC, ETH, BNB, LTC, SOL and XRP against USDT. Aggregate to 1h, 4h and 1d. Fit on the first four pairs only. January, April and July 2024 start expanding-window evaluations with overlapping labels removed. July covers one month. This selected sample overlaps earlier development research. No sealed confirmation data is used. Phase 24 loss attribution and up to 120 recent depth observations per pair are read separately if available. Recorded depth is never backfilled into training.

Compare trend, breakout, support bounce, taker pressure and three classifiers (logistic, LightGBM, XGBoost at 0.55). Enter next open on aligned four-bar boundaries and exit the fourth close. Deduct 30 bp round trip or 45 bp under stress. Each active pair receives one sixth of equity. DD estimates simultaneous holding-period lows relative to prior settled peaks. Rank by passing, having ≥100 trades and mean net. Require ≥100 trades, positive net and stress, profit factor >1.30, DD ≤15%, positive unseen group and all three periods, positive lower 95% bound from 20,000 joint seven-day block resamples and positive Bonferroni-adjusted bound across these 28 tests. This correction excludes previous studies. Sparse samples and shared exposures limit inference.

Only qualifiers enable a prospective SQLite journal. Each pair starts with 1,000 virtual USDT per strategy. Use the final fold model, closed signals, active spot sessions and fresh timestamped Binance bid/ask with sufficient displayed size. Allow 60 seconds for entry, charge 15 bp per side and close on an eligible quote at or after expiry. Missed entries stay missing. Outages can delay exits. Separate sleeves drift from equal weights. No broker orders. No return is guaranteed.

## Phase 26 · Robustness

Run `.\start.ps1 -Phase26` on Windows or `./start.sh --phase26` on macOS/Linux. Visit http://127.0.0.1:8789/ locally. Uses the free Phase 25 dependencies and public Binance Spot history, with no credentials or exchange order interface. Keep the Phase 24 and 25 caches. First setup can fetch missing history. Use `.\phase26-startup.ps1 Install`, Status or Uninstall after setup for a hidden Windows sign-in shortcut. Run one instance. Removing a shortcut does not stop a running process. Check data/phase26/service.log and respect any provider cooldown before restarting.

The Phase 25 replay writes one local CSV per method and timeframe. It attributes losses to gross moves or costs and counts positive eight-bar returns across closed 15m, 1h, 4h and 1d candles. This diagnostic covers the original six pairs only. Phase 26 uses daily and completed weekly information on 40 development and ten separately selected USDT pairs from January 2021 through August 30, 2024 UTC. The held panel tests asset transfer on shared dates. It is not an independent future market. Gaps reset indicators and exclude spanning trades. Incomplete histories and panel selection can bias results.

Protocol v1 in server/panel26.py freezes four methods. Compare trend, technical candidates filtered by logistic regression, an equal probability ensemble of logistic regression, LightGBM and XGBoost, and weekly confirmation. Models fit on development pairs with completed, purged labels before each 2022, 2023 and 2024 fold. Use a 5M USDT trailing median turnover floor, 0.55 classifier cutoff and entry at next open on four-day boundaries. Each equal sleeve risks a nominal 1% at 1.5 ATR with exposure capped at 100%. Target 3 ATR, trail 2 ATR from prior closed highs. Stops take precedence on ambiguous bars. Gap losses can exceed nominal risk. Exit after four days at most. Apply 30 or 45 bp round-trip costs on invested value. DD uses joint trade lows relative to previous settled peaks.

Require ≥300 trades, PF ≥1.5, DD ≤12%, positive mean after both cost assumptions, all three folds positive and a positive adjusted lower expectancy bound on each panel. Resample joint 14-day blocks 10,000 times, using the 0.625th percentile of mean outcomes across four methods. Earlier experiments are outside that adjustment. Missing bounds fail. XGBoost selects the faster verified device by median of three fits. Results are cached in data/phase26/results.json. Preserve this file and avoid tuning on the held panel.

Only methods passing both panels activate a separate SQLite paper journal. Each symbol starts with 1,000 virtual USDT per method. Final fold models use closed signals and only eligible fresh production quotes can fill. Entry window is three minutes after an aligned UTC open. Offline periods can delay exits and miss signals. No guaranteed returns.

## Phase 27 · Portfolio rotation

Run `.\start.ps1 -Phase27` on Windows or `./start.sh --phase27` on macOS/Linux and visit http://127.0.0.1:8790/. Hidden Windows sign-in startup after setup uses `.\phase27-startup.ps1 Install`, Status or Uninstall. Run one instance. Removing the shortcut does not end the current process. No new packages, accounts, fees or orders. The dashboard only reads the local research report. First use requires permitted access to public Binance data. See data/phase27/service.log if unavailable. Keep study.json to avoid reopening the holdout.

Read the [frozen design and research references](docs/phase27.md). Select the 50-pair development panel or the separate 10-pair test, then click a row to compare its cumulative curve with buy-and-hold. The two panels share dates and cannot establish future performance. The test uses Saturday or earlier information for Monday open decisions, one-third slots and zero-yield USDT cash. Weekly ranking correlation measures association with the next open-to-open week among eligible assets. Positive weeks count correlations above zero. Taker volume is a flow proxy. BTC perpetual funding is a lagged indicator only. Missing funding disables that rule. Missing spot marks block the study.

Costs are illustrative. Earlier research.py and walkforward.py include fill friction in prices and separate fees. The ledger records entry costs and fees pro rata on sales. Phase 23 separates spread/slippage and fees. Phase 24–26 historical signals subtract fixed round-trip costs. The optional replay audit checks all Phase 25 CSV rows for that convention and compares them with 15 bp on each side. Phase 27 solves for investable equity after charges on actual purchases and sales. Fees shown are cumulative outlays divided by initial capital. Gross minus net also reflects compounding. Drawdown uses daily open marks and may miss intraday losses. The report checks conditions for further research only.

## Phase 28 · Research center

Run `.\start.ps1 -Phase28` or `./start.sh --phase28` and open http://127.0.0.1:8791/. Uses the existing stack plus free psutil. Only public Binance data for historical analysis, no order routes or accounts. After setup, Windows hidden startup uses `.\phase28-startup.ps1 Install`, Status or Uninstall. Start one instance. Removing the shortcut leaves running processes alone. Keep data/phase28/comparison.json to preserve the frozen evaluation. See [the protocol and coverage amendment](docs/phase28.md). First study run requires authorized network access. If unavailable check data/phase28/service.log. Incomplete price histories are rejected.

The system tab checks loopback page responses on ports 8778–8790, Shadow heartbeat and selected collector records. Page reachability cannot establish individual worker correctness. Live portfolio coverage counts distinct marked minutes and UTC dates. Backfilled candles do not restore missing forward observations. Phase 19 and 23 expose schedule metadata only, never protected returns. Phase 24 days cover retained depth samples. CPU, RAM, free disk and, if available, NVIDIA utilization are host metrics. Alerts are on-screen while open. Requests share a 30-second health and five-minute summary cache. Closing the page stops polling without changing existing workers.

The local SQLite catalog stores normalized summaries and source references, not copies of raw markets. Early project milestones without distinct return reports use linked records from the main backtests, setup observation, forecast, liquidity, context and evidence tables, league marks and grouped legacy ML audits. Phase 15 and 16 returns use last recorded marks. Counts and time windows differ across sources. Never rank cumulative performance against per-signal averages or sum overlapping outcomes. An absent source is unavailable. The signal audit checks time ordering and costs, compares Phase 23 development regimes and the Phase 27 rank tests. Tests perturb future prices to verify signal timing. These checks do not establish that every historical model is free of leakage.

BTC and ETH use identical frozen rules with weekly Monday trades based on Saturday closes. Stress at 22.5 bp per side vs 15 bp. The earlier period is a reverse-time test and ETH is one control. Results are descriptive and cannot automatically enable a paper strategy.

## Phase 29 · BTC exposure

Start `.\start.ps1 -Phase29` on Windows or `./start.sh --phase29` on macOS/Linux. Open http://127.0.0.1:8792/ or follow the link from Phase 28. After setup use `.\phase29-startup.ps1 Install`, Status or Uninstall for hidden sign-in launch. One instance only. Removing the shortcut does not stop an existing process. No added packages, accounts, brokerage interfaces or subscriptions. Keep data/phase29 local. See service.log if data is unavailable.

See the [frozen protocol](docs/phase29.md). Compare three historical panels and select a method to examine target weights, every drawdown ≥10%, losing rounds, whipsaws, regime returns, 10,000 four-week bootstrap paths and the hypothetical shock. The blue bars show target weights. Multiplying the stressed wealth by one minus 30% of maximum target exposure is a sensitivity calculation with fixed decisions, not a synthetic quote or an intraday simulation. Drawdowns use daily opens. A losing round can span several weight changes and ends only on reaching cash. A forced terminal sale cannot count as a whipsaw. The Phase 23 adaptive result is separate because its hourly multi-asset holdings and dates differ. BTCUSDC changes the quote currency and overlaps previously observed BTC markets.

Initial launch records a code fingerprint, schedule and immutable panel reports. The 26-week future test starts after previously reserved experiments. The service checks hourly, downloads the reserved BTCUSDT data only after release and evaluates once. Keep protocol.json, cached sources and reports. A changed fingerprint blocks scoring. Even a strong future result cannot reverse a failed historical gate. Only qualifiers may start a new isolated SQLite paper account at 10,000 USDT per rule. Signals stop at Saturday close. Within five minutes of Monday UTC open, a fresh active spot bid or ask with adequate displayed size can mark a simulated rebalance. Fees and friction total 15 bp per side. Missed slots are never filled retrospectively. There are no real orders.

The gap view compares missing minutes between recorded Phase 15/16 marks against Windows session event IDs 7001/7002 where readable and local feed evidence. Only event times and IDs are queried, with no account names. Refreshes on demand every 15 minutes. No system logs on unsupported platforms, and timing matches cannot prove causes. This diagnostic never writes to either experiment.

## Phase 30 · Live paper lab

After the usual setup and web build run `./start.sh --phase30` on macOS/Linux or `.\start.ps1 -Phase30` on Windows. Open http://127.0.0.1:8793/ or use the Phase 28 research center. On Windows use `.\phase30-startup.ps1 Install` for hidden startup at the next sign-in. Status and Uninstall are also supported. Uninstall removes the shortcut only. Run one instance. Closing the browser is fine. The computer and worker must be awake and online to collect quotes. No keys, extra subscriptions or exchange order routes.

- Twelve independent 10,000 USDT virtual accounts in data/phase30/lab.sqlite. Each mode compares buy and hold, SMA 200, two-week majority confirmation, dynamic exposure, staged exposure and majority of SMA 50/100/200. This exploratory comparison grants no approvals and changes no frozen studies. Overlapping market periods are not independent evidence. No profit guarantee.
- Monday 00:00 UTC through 00:04:59 UTC uses the Phase 29 rules through the Saturday UTC bar. Strict skips missed slots. Flexible can check again until Tuesday 00:00 UTC exclusive. It uses the Sunday close as a second check, takes the smaller adjustment supported by both signals and holds on disagreement. Preview plans change with closed bars and current quotes. Pause skips due slots, persists across restarts and leaves existing positions and marks intact.
- Only eligible Binance Spot BTCUSDT public WebSocket bid/ask quotes within five seconds and a spot trading check under 30 seconds old qualify. A subsequent event at least 250 ms after calculation is required. Simulated fills use the trading side, 5 bp adverse slippage and 10 bp fee. Skip insufficient displayed size, ignore adjustments below 0.01 USDT. Costs include fees, slippage and half spread against midpoint. Current holdings are valued at bid. No hypothetical exit fee is deducted until a sale.
- The log records one outcome per account per weekly slot. Missed windows are recorded on restart without retroactive fills. The curve samples observed minute marks. Lines between points do not imply continuous coverage. Maximum drawdown only covers recorded marks. Cumulative reports at 7/30/60/90 elapsed days from registration use only marks before the cutoff, with coverage and last observation time. Offline gaps can hide losses. The chart remains full-history when selecting a report. Check data/phase30/service.log if unavailable.

## Phase 31 · Swing Trading

Start Phase 28 and follow Swing Trading or open http://127.0.0.1:8791/?swing31. With the existing Phase 24/26/27 Binance Spot archives, run `python -m server.swing31` to verify all 60 daily series, then `python -m server.study31` for the cached report in data/phase31. Missing archives are unavailable. No new subscriptions, network calls or market orders. The page registers an isolated 10,000 USDT SQLite research account only for a rule passing both panels. There is no live execution worker in Phase 31.

Starting 3 Jan 2022 through 10 Jun 2024 UTC, each of three chronological folds starts flat and carries cash forward. Fixed rules, no parameter fitting. Entries use next open after a closed-bar signal. Select up to ten pairs per panel by 30-day median USDT turnover ≥5M. Fixed candidate lists and reused 50/10 panels carry selection bias. These are exploratory results, not independent confirmation. Hold limits for EMA crossover, 20-day breakout, pullback and Bollinger reversion are 14/10/7/2 days. Stop and target use 1.5 and 3 times 14-day ATR. Earlier exits possible. Gaps fill at open, stop wins ambiguous bars. Up to four positions, 25% allocation and 1% planned risk per entry. Gaps can exceed this risk. Combined cost assumption 15 bp each way, stress 22.5 bp.

Rank by annualized daily Sharpe. Require ≥300 trades, positive net and stressed returns, all folds positive, close-based drawdown ≤12%, profit factor ≥1.5 and positive adjusted lower mean daily return from 10,000 moving-block resamples (14 days, 2.5%/4 tail) on each panel. The adjustment covers these four rules only. No guarantee of profit.

## Phase 31.5 · Swing diagnostics

Open http://127.0.0.1:8791/?swing31#diagnostics via the Phase 28 service. Select a panel above the analysis and a rule inside it. After Phase 31, `python -m server.diagnose31` also builds the local cache in data/phase31_5. The report is keyed by its version and the original study file digest. The first run needs the same local daily archives. The audit rejects a mismatch in trade counts, wins, costs, drawdown, fold returns or total P&L. No new feeds, account approvals or orders.

- The same trades are grouped by symbol, BTC close relative to its 50-day SMA (outside ±5% is trending), exit and signal close distance from EMA 20 in ATR units. Use only the signal day and earlier. Gross is the price movement on the actual simulated sizes. Costs are modeled both ways. The three largest profitable pairs are compared with all positive pair contributions.
- Recovery uses full days after a stop until original expiry, excluding stops on the final day. A close reaching entry and a high touching target may overlap. These hindsight observations never affect signals.
- Separate replays test a 2 ATR stop at unchanged risk cap and target, a one-day delay with renewed liquidity and ATR checks inside each fold, and skipping entries during BTC downtrends. The reported point change compares total returns. The 95% interval estimates the mean paired daily return difference in basis points with 5,000 circular 14-day block resamples. Intervals are exploratory and unadjusted for multiple comparisons. Reused panels cannot confirm a new rule. Daily bars cannot resolve intraday timing.

## Phase 32 · Day Trading

Open http://127.0.0.1:8791/?day32 through Phase 28. Select any strategy row and expand a historical trade. With the Phase 18 archive installed, run `python -m server.intraday32` to validate and `python -m server.day32` to cache the study in data/phase32. The page can build the same cache on first use. A missing or incomplete input is unavailable. No new keys, feeds, orders or account promotion.

- Previously studied Binance Spot BTC, ETH and SOL against USDT. Validate 105,120 contiguous 5m bars per pair, trim partial Bangkok days, warm up for 64 days and evaluate 5 Oct 2024 through 31 Jul 2025 in three consecutive 100-day periods. Fixed rules, no fitting. The 1D and 4H regime compares closes with SMA20 and EMA20 respectively. The hourly features use four-hour momentum, higher highs and lows, and 48 hourly returns for BTC correlation. Filtered rules avoid negative BTC momentum when correlation ≥0.6. Session VWAP uses typical prices. Prior-session volume profile approximates the point of control using the most active of 24 price bins. Both are candle estimates.
- Compare basic resistance breakout, filtered breakout, VWAP pullback and recovery after a low below support. Levels use the preceding 16 closed 15m bars. Confirm with a subsequent rising 5m bar, then simulate at next open. Exclude the first and final 30 minutes. Reject planned net reward/risk below 1.25 at signal or entry. Stop and target are 1.5 and 3 times 15m ATR(14). Resolve gaps at open and ambiguous touches stop first.
- Independent 10,000 USDT portfolios. One position, up to three entries daily, ties in BTC/ETH/SOL order. Allocate ≤25%, budget 0.5% risk or 0.25% above 1% 15m return volatility over 32 bars. Stop entering after a realized 1% daily loss. Losses may overshoot. Close by three hours or Bangkok midnight. Costs assume 15 bp per side including friction, stress 22.5 bp. Drawdown uses estimated liquidation at 5m closes and actual simulated exits.
- Screen only. Rank by annualized daily Sharpe. Require 50 trades, positive normal and stressed returns, all periods positive, DD ≤12%, PF ≥1.5 and positive lower bounds for both daily return and paired excess over basic breakout. Bounds use 10,000 moving-block samples of 10 days, lower tail 2.5%/4. The baseline is a comparator only. Reused archives and assumed fills do not establish future performance.

## Phase 33 · Scalping feasibility

Open http://127.0.0.1:8791/?scalp33 through Phase 28 or run `python -m server.scalp33`. The report reads local Phase 24 depth snapshots, Phase 18 taker flow and Phase 20 probes. Keep the existing collectors running for new data. No extra provider subscriptions, new stream, orders or simulated portfolio. The page refreshes roughly once per minute over at most seven rolling days. Controls change the view only.

- BTC, ETH and SOL against USDT. Require increasing update IDs, valid uncrossed ten-level books, receipt intervals of 55–65 seconds and no gaps across each observation. Match the last minute closed at least five seconds earlier with its recorded Binance close (receipt within −3 to +5 seconds of the minute boundary). Receipt times are local. Flow publication times are approximate. Missing data is never interpolated.
- Compare all observations, top-ten notional bid imbalance ≥20%, closed-minute taker buy imbalance ≥20%, and both together. Each sample starts at the next snapshot, then exits 1, 3 or 5 intervals later. Samples do not overlap within a series. Size is 100, 1,000 or 10,000 USDT divided by best ask. Walk asks then bids for that quantity. Report inadequate size separately. Midpoint, depth-adjusted and net returns are means in basis points. Assumed fees are 10 bp per side, stressed to 15. Phase 20 probes show separate median book costs and buy arrival changes after at least 250 ms.
- The fixed 1,000 USDT one-minute dual-filter screen requires all three assets to have a book within three minutes, ≥95% paired flow, ≥300 usable events over ≥5 observed Bangkok dates, no size failures, available probes, positive net and stressed means and a positive lower 95% bootstrap limit on equal-weighted daily means (5,000 draws). Partial days count. This exploratory check can only justify further study. Sparse snapshots do not measure sub-minute profitability, exact latency or execution. No bot is activated.

## Phase 34 · News and market reactions

Use http://127.0.0.1:8791/?news34 through Phase 28. The Phase 28 background process checks official [Federal Reserve](https://www.federalreserve.gov/feeds/feeds.htm), [ECB](https://www.ecb.europa.eu/home/html/rss.en.html) and [Ethereum](https://blog.ethereum.org/en/feed.xml) RSS feeds while the computer is awake. No account, paid API, remote model, social scraping or order changes. The journal at data/phase34/events.sqlite keeps headline metadata, publisher time and immutable local first receipt by canonical link. English headline keywords assign a topic only. Original links open on request. No article downloads.

- Checks are at least 30 minutes apart, respect feed TTL and Retry-After, and persist across restarts. Restricted sources remain blocked. A stale source does not imply a quiet market. The first successful batch per source is archive-only. Subsequent deliveries over one hour late are excluded. Feed dates may have limited precision. The page shows up to 20 recent headlines per source. Counts cover the whole journal.
- Research uses the last 90 days of timely arrivals. Use the first full minute after receipt, separate overlapping releases by four hours and compare 15/60/240-minute BTC, ETH and SOL windows with the same time one day earlier. Only complete on-time closed Binance one-minute bars from Phase 18 qualify. Gaps and backfills do not enter comparisons. The 60-minute summary compares high-low range and worst low, both relative to opening price. Other events can affect either period. No causal, directional or profitability claim. No historical replay as fresh news.

## Phase 35 · Research trading planner

After setup and a web build run `.\start.ps1 -Phase35` or `./start.sh --phase35`. Visit http://127.0.0.1:8798/ or use the Research Center link. Windows hidden sign-in shortcut commands are `.\phase35-startup.ps1 Install`, Status and Uninstall. Only one instance is allowed. Close the browser freely. The computer, connection and worker must remain active. Keep Phase 28 running for local Phase 34 news. No paid service, AI key, broker or order route. This observer has no approved strategies. It never places or books orders, even with score 100. Existing portfolio settings remain separate.

- Live Scan displays long-only BTC, ETH and SOL research previews from Binance Spot. Star symbols for a browser-local Watchlist. The queue shows frozen plans. Compare those with Journal and Performance. Quotes must be fresh and session-eligible. Missing inputs suppress the scan or block confirmation. Scoring uses 20 for daily and 4h trend, 15 hourly technicals, 15 support proximity, 15 positive depth and taker pressure, 10 timeframe alignment, 10 news coverage without a timely headline in the past hour, and 15 cost checks. Scores are rule weights, not probabilities. Live headlines have polling delay. Phase 31/32 results are context only, Phase 33 scalping is disabled.
- Rising means SMA5 above SMA14 on closed 1D/4H/1H/15m/5m bars. Position uses 4h ATR when daily and 4h trends agree upward with hourly ADX ≥30 and positive momentum. Otherwise rising 4h and 1h select swing with hourly ATR, else day with 15m ATR. Independent 10,000 USDT reference, ≤25% allocation and 0.5% planned loss. Zone extends 0.15 ATR under entry. Stop 1.5 ATR, targets 1.5/3/4.5 ATR. Each target shows a separate full-exit estimate. Costs use actual bid/ask for observations, 10 bp fee and 5 bp adverse slippage per side. Gaps can exceed planned loss.
- Freeze first available observation per 5m close when no active plan. HOLD stays in the journal. A score ≥70 is necessary, with positive flow, news clearance, TP2 reward/risk ≥1.25, spread ≤5 bp and risk filters. Wait for rising 5m/15m trends and an eligible ask inside the frozen zone with sufficient size. Entry validity 1h/4h/1d, tracking limit 3h/7d/30d. Day observations end by Bangkok midnight subject to the next available quote. TP1 activates a 1.5 ATR trailing stop. TP2 is a milestone. TP3, stop or timeout triggers a full hypothetical exit. Both legs require later events with ≥250 ms delay. Observations sample around twice per second and can miss brief touches. A restart, pause or quote gap over five seconds interrupts the observation. No backfilled outcomes. Pause persists, keeps previews available and affects only Phase 35. Score statistics use completed cases and independent notional amounts, not a portfolio return.
- `python -m server.replay35` uses the Phase 18 research archive for a separate diagnostic at UTC midnight over 180 days, next open inside a technical zone, TP3 or trailing stop with stop first on ambiguity, maximum three hours. Excludes live book, flow, news and full confirmation rules. Never use this result to approve trading. Local database, report and logs are under data/phase35.

## Phase 36 · Unified dashboard

Bookmark [Paper Desk overview](http://127.0.0.1:8791/?hub36). This is part of the local Phase 28 service. After setup and web build, run `.\start.ps1 -Phase28` or `./start.sh --phase28` if it is not already running. Existing Windows Phase 28 sign-in startup also runs the dashboard. No extra port, paid data, API account or subscription. Each study still needs its own worker. Closing a page does not stop the workers.

- Search the side menu by name or phase number. On a phone use the menu button. Phases 16–35 open inside the dashboard. The protected original desk, accounts, 90-day study and related pages use the same browser tab with an Overview link at the top. Direct local links continue to work. Use System health to locate unavailable or stale services. An online process does not guarantee fresh data.
- The snapshot reads fixed local GET routes only. It shows the latest Phase 35 rule scores, queue, news status, 90-day calendar progress and observed minute coverage separately. Refresh approximately every six seconds, service checks every 30 seconds. No execution prices or global trading switch on the overview. Controls in each underlying service retain their own scope. Pausing or resuming the 12 Phase 30 accounts requires confirmation.
- Six portfolio tabs show independent accounts. Net profit equals equity minus initial capital. Rank by percentage return only within a study. Never combine USD and USDT or add independent trial balances. Fees and available price costs are already reflected in equity. Price costs include reported slippage for the league and Phase 16, and spread plus slippage for Shadow and Phase 30. A dash means missing or inapplicable. The main desk has no cross-currency ranking. Historical experiments retain their original reports and gates.

## Phase 37 · Prospective evaluation

Open [Forward testing](http://127.0.0.1:8791/?hub36#37) in the local hub. The Phase 28 background process polls the two local journals every five minutes without a browser. Existing Windows Phase 28 sign-in startup includes it. The first launch fixes the next minute as the start in `data/phase37/forward.sqlite`. Preserve this file. No extra subscription, order submission, or changes to the earlier 90-day study.

- Only records from registration up to the exclusive cutoff count. Day 7, 30 and 60 snapshots are descriptive. Only day 90 is evaluated. A missed checkpoint uses timestamped records already captured before its cutoff. Missing databases defer the snapshot. Offline periods stay missing.
- Primary outcome is mean net USDT per verified closed Phase 35 plan created during the study across all symbols. Each observation is independent of portfolio accounting. Entry uses ask plus 0.05%, exit uses bid minus 0.05%, with 0.1% fees per side. Stress subtracts another 50% of the difference between midpoint gross and net. HOLD, cancelled and expired plans have no assigned profit.
- Require 50 closures across 20 distinct 24-hour exit periods, no interruptions, invalid records or open confirmed plans, a positive stressed mean and a positive lower bound of the 95% interval. Resample 5,000 paths of circular seven-day blocks jointly across symbols including inactive days. No interval with fewer than 14 days, fewer than two active days or any empty resample. This is conditional on captured observations. Downtime can bias the sample. No automatic promotion or profit guarantee.
- Phase 30 is descriptive. Compare each BTC portfolio from first to last recorded bid valuation against buy and hold within its own mode. Costs are already reflected. Drawdown uses observed minutes only. Coverage and longest gap refer to BTC marks only, not Phase 35 uptime.

## Phase 38 · Paper Desk × Freqtrade

Open [the comparison](http://127.0.0.1:8791/?hub36#38) through Phase 28. Select a team for per-asset results, prior BTC regime, exits, price excursions and post-reversal moves. Only a completed local report is served. No exchange client, trading key, order submission or paid service is needed.

Run once from the repository with the main Python 3.12 environment active and Phase 18 history prepared. On Windows replace `data/phase38/env/bin/python` with `data\phase38\env\Scripts\python.exe`. Keep the Freqtrade dependency separate.

~~~sh
python -m server.archive38
python -m venv data/phase38/env
data/phase38/env/bin/python -m pip install -r research/phase38-requirements.txt
data/phase38/env/bin/python -m server.signals38
python -m server.arena38
~~~

The preparation uses the existing BTC, ETH and SOL research archive, checksum-checked BNB Binance Spot monthly files and the reviewed [Strategy001](https://github.com/freqtrade/freqtrade-strategies/blob/main/user_data/strategies/Strategy001.py) under a pinned SHA-256. A changed community file fails closed. Only signals38 runs in the isolated environment. All archives, external code, environment and results stay under ignored data/. The simulator reuses arena.json after completion. Preserve it as an experiment record.

- Jan–Jun 2022 trains one FreqAI LightGBM classifier per asset on next-open to six-hour net direction, purging seven bars. Enter at probability ≥0.55, exit below 0.45 or after six hours. Evaluate July 2022 through July 2025 UTC. Previously studied history and a fixed selection of surviving assets limit inference.
- Compare Phase 16 hourly signals, Freqtrade 2026.11 SampleStrategy, Strategy001, FreqAI, buy and hold and a two-consecutive-reversal variant. Both 5m examples use hourly signals. All teams share a custom simulator. Native ROI rules, live order handling and original portfolio sizing are outside this comparison.
- Start with 2,500 USDT per asset and reinvest within each sleeve. Next open, 15 bp per side including 10 bp fee, stress 22.5 bp. Active stops and trailing distance 2%, target 4%, stop first on conflict, trail updated after close, 72-hour cap except ML. Hold exits at the end. Missing 12–13 UTC March 24 2023 triggers active liquidation at the next observed open and indicator restart with 200 bars of warm-up. Hold spans the gap.
- Hourly close drawdown, annualized daily Sharpe at zero risk-free rate, regime P&L by prior BTC 30-day return beyond ±5% excluding the first 31 days. MFE/MAE exclude exit-bar extremes. Subsequent open changes exclude gaps. Exits are descriptive, and waiting changes later entries too. No model promotion or guarantee.

## Phase 39 · Crypto vs cash and original five-minute examples

With the prepared Phase 18 archive, Phase 38 CSVs, verified Strategy001 and isolated Phase 38 environment in place, run `python -m server.phase39` from the main environment. Open [Crypto vs cash](http://127.0.0.1:8791/?hub36#39) in Phase 28. The report is generated offline once and cached in data/phase39/comparison.json. Select a rule to compare month-end values. A missing report shows unavailable. No keys, external services, trading or changes to ongoing studies.

- July 2022 through July 2025 UTC. Start with 10,000 USDT split equally across BTC, ETH, SOL and BNB. Compare holding, half invested initially without rebalancing, Monday SMA 50 above 150, daily breakout above the preceding 90 closes with exit below the preceding 45, and Monday exposure of one third per SMA (60, 120, 180) below price. Partial tier changes under 5 percentage points are skipped. Each asset has its own cash balance earning zero. Only actual midnight opens and 23:00 hourly closes are used. The two missing intraday hours do not affect these endpoints.
- A candidate must beat hold under both cost assumptions, or trail by at most 5 percentage points in both while reducing baseline maximum drawdown by at least 20% relative. The final 12 months show a continuous portfolio from August 2024, without resetting. Average exposure uses close values before the last liquidation day. Sharpe uses daily changes, zero risk-free rate and 365 days.
- Separate BTC, ETH and SOL test from 2 August 2024 to 31 July 2025 UTC after one full day of warm-up. Freqtrade 2026.11 SampleStrategy and Strategy001 use their original 5m signals, timed net ROI schedules, price stops and signal profit restrictions. Both use the Paper Desk simulator with full fills. At open handle breached stops, eligible sell signals and ROI, then stop before target within a bar. The original exchange matching and order queue are outside this test.
- Each cohort has its own equal-weight buy-and-hold reference. Closed signals execute at next open. Charge 0.15% per side including 0.10% fees, stress at 0.225%. Liquidate at final close and measure drawdown on daily closes. Previously studied assets and dates limit generalization. No automatic promotion or guaranteed profit.

## Phase 40 · Matched exits

With Phase 38 CSVs in place run `python -m server.phase40` once from the main environment. Open [Exit comparison](http://127.0.0.1:8791/?hub36#40) in Phase 28. Select a signal to inspect paired trades, costs, drawdown, asset contributions and sensitivity to the top three wins. The dashboard only reads data/phase40/exits.json. No new service, credentials, orders, model promotion or dependencies.

- Study reused July 2022–July 2025 Binance hourly BTC, ETH, SOL and BNB history. Three long-only entries use the Phase 16 hourly scan, a close above the preceding 480 hourly highs inspired by [Jesse TurtleRules](https://github.com/jesse-ai/example-strategies/tree/master/TurtleRules), and a close below the lower 100-bar two-sigma Bollinger band with MACD(21,42,9) negative and positive histogram adapted from [Hummingbot MACD BB](https://github.com/hummingbot/hummingbot/blob/master/controllers/directional_trading/macd_bb_v1.py). This compares adapted ideas, not full engines.
- Signals and 20-bar ATR come from closed candles. Enter at the next open. Cross 1 or 2 ATR stops with either a fixed 2 ATR target or a trail activated at +2 ATR, tracking the high by 2 entry ATR starting next bar. Open gaps through a barrier exit at open. Stop first on ambiguous bars. Exit at 480 bars or the end. Missing hours close at next available open and restart indicators with at least 200 bars.
- Each coin starts with 2,500 USDT. Wait for all four exits before another entry in that coin. Use the lowest prior stressed balance capped at initial capital. Identical units risk about 1% at the wider stop including stressed costs, capped at 25% notional. Gaps can lose more. Charge 0.15% per side, stress 0.225%. Full buy and hold is only context. Drawdown uses hourly close marks.
- Compare tight trailing versus wide fixed by paired net USDT difference per trade. Exploratory 95% percentile interval from 5,000 circular four-week block resamples by entry week, pooled across symbols, minimum 50 trades and 20 entry weeks. No multiple-test adjustment. Excluding top wins subtracts their profits without replaying positions. Shared sizing and lockout make results conditional and unsuitable as standalone forecasts.

## Phase 41 · Rotation vs BTC

With Phase 24 daily history prepared, run `python -m server.phase41` in the main environment. Open [Rotation vs BTC](http://127.0.0.1:8791/?hub36#41) through Phase 28. Choose weekly or monthly and Top 1–5 to inspect the buffered policy's equity and historical holdings. Reads the first completed data/phase41/rotation.json. No credentials, new subscriptions, market requests, orders or automatic promotion.

- Use only the original Phase 26 development panel of 40 Binance USDT pairs, excluding FTT, LUNA, SRM and XMR. This reused convenience sample has selection and survivorship bias. Require complete real prices. Each 10,000 USDT run starts 1 November 2021 and liquidates at the 1 June 2024 UTC open. Benchmarks hold BTC or an equal initial allocation to all 40 without rebalancing. These dates differ from Phase 39.
- At Monday or first-of-month opens rank by positive 90-day returns strictly above BTC, requiring 30-day median turnover of at least 1M USDT. Use closes through two calendar dates before execution. Each eligible slot gets 1/k, unused slots stay in zero-yield cash. The first control uses rank only. The second also exits to cash at scheduled reviews unless BTC closes above its 200-day SMA. The main rule adds two ranks of retention for still-eligible holdings and skips unchanged membership drift under 5 percentage points per asset.
- Pay 0.15% per actual buy or sell including initial and terminal trades. Stress at 0.225%. Equity charts start before costs then use monthly boundary opens after trades. Drawdown uses daily opens. Primary rules must be profitable and beat both benchmarks at both costs. Require positive lower bounds on compounded relative wealth against both references from 10,000 paired circular three-month block resamples of 31 monthly returns. Lower tail 0.05/20 across ten main rules and two references. Controls are descriptive only. Short samples and reused history cannot establish future performance.

## Phase 42 · Transfer tests

Read the [preregistered protocol](docs/phase42.md). In the main environment run `python -m server.archive42` for the public Binance daily archive, then `python -m server.phase42` once. Open [Transfer tests](http://127.0.0.1:8791/?hub36#42) in Phase 28. Choose a panel and full or half initial capital. Preserve data/phase42/ including protocol.json and validation.json. The service only reads the cached result. No paid service, keys or broker orders.

Four Phase 41 rules run on 10 new assets plus BTC in an earlier period, 10 familiar assets plus BTC later, and the new assets later. The familiar subset differs from the original 40. Dates were outside Phase 41 selection for the two later panels, but can overlap other studies. BTC has 210 warm-up days, other coins need 92 for momentum and lag. IMX lacks seven earlier unused days. All required bars are mandatory. If no asset has positive contribution, the leader and exclusion result are unavailable. Replacing a profitable asset can improve returns because the whole ranking changes.

An unchanged rule and budget must pass every panel. Only then can the builder stage a separate halted SQLite simulator under data/phase42/paper/. It never starts trading or feeds historical prices to orders. An empty eligibility list creates no accounts. Prior studies remain separate.

## Phase 43 · BTC, altcoins or cash

With Phase 24 and Phase 42 archives present run `python -m server.phase43` once in the main environment. Open [Regime comparison](http://127.0.0.1:8791/?hub36#43) through Phase 28. Pick a panel and filter the journal by state. Only the cached data/phase43/regimes.json is served. Offline history only. No order submission, paid feeds, new dependencies or automatic promotion.

The same three research panels as Phase 42 are reused. ETH/BTC is a ratio of aligned ETH and BTC USDT closes, used as context only outside the familiar panel. BTC dominance is unavailable because authorized free history for this period was not verified. Breadth counts the fraction of ten altcoins beating BTC over 30 days. Correlation is the mean of all distinct pairs of daily returns in the 11-asset basket over 30 days.

Every Monday at the UTC open, use prices through Saturday. In priority order, go to cash more than 3% below BTC SMA200, target 25% BTC at high volatility, then 50% BTC within ±3%. High volatility requires 30-day daily BTC standard deviation ≥4%, or ≥2.5% with correlation ≥0.80. Above the band, if breadth ≥60% and ETH/BTC rises over 30 days, target three equal positive 30-day leaders beating BTC with median 30-day quote volume ≥1M USDT each. Otherwise, including fewer than three qualifying names, hold BTC. No rebalancing while targets stay unchanged.

Compare with BTC above its SMA200 and cash otherwise, holding BTC, holding 11 equal initial stakes and idle cash. Start with 10,000 USDT. Charge 0.15% on turnover and stress at 0.225%. Assign opening costs to the new state and terminal costs to the last. Mark at daily opens. Require positive net and stress beating both holds, drawdown ≤30% and positive relative lower bounds using 10,000 paired circular 28-day block resamples with a 0.05/6 lower tail. The panels overlap and were previously studied. Results are exploratory.

## Phase 44 · System audit

With the Phase 41–43 archives and reports present, create an isolated audit environment with `python -m venv data/phase44/env`. Install the free external engine via `data/phase44/env/bin/python -m pip install -r research/phase44-requirements.txt` (Windows uses `data\phase44\env\Scripts\python.exe`). From the main environment run `python -m server.phase44`. Open [System audit](http://127.0.0.1:8791/?hub36#44). Preserve data/phase44/review.json. This is a cached snapshot, not a live monitor. No trading, provider calls or study resets.

- Read-only, per-database reconciliation of Phase 15, 16, League and Shadow. Recompute cash, inventory, partial-sale basis, realized gain and fees from stored fills and fixed study settings. Check linked quotes, receipt age, adverse price difference and order quantities. Slippage is already in the price. This does not verify upstream authenticity, exact historic tick rules or unrecorded orders.
- Backtrader 1.9.78.123 processes the same Phase 43 targets and actual daily bars. Size at the open using independent bisection, sell first and charge the same cost. Check daily open equity, cumulative fees and cached results within 0.00001 USDT equivalent. Recompute each decision after physically removing subsequent bars. This tests implementation, not market impact, data quality or future profitability.
- Compare weekly Top 2 across Phase 41 and 42 with an additional common-universe replay. Original periods have unequal lengths. Compare each Phase 43 altcoin week as an isolated round trip, changing one boundary by one day or holding BTC instead. Early entry assumes immediate execution at the opening after the signal close. Use identical names, 0.15% each side and only complete windows. These small, overlapping samples and previously selected surviving assets cannot validate a new rule.

## Phase 45 · Market intelligence

Open [Market intelligence](http://127.0.0.1:8791/?hub36#45) on Phase 28. The read-only page refreshes every minute while open. No new service, model training or order path. For optional history run `python -m server.archive45` in the project environment. It caches [Alternative.me Fear & Greed](https://alternative.me/crypto/fear-and-greed-index/) and checksum-verified [Binance public archives](https://github.com/binance/binance-public-data) under ignored data/phase45. Respect cooldowns. The dashboard reads local files only.

* The 103 BTC spot weeks use Phase 38 hourly opens from 4 July 2022 through 24 June 2024 UTC. Each Monday buy and exit next Monday with 0.15% assumed cost per side. Compare each filter separately with buying every eligible week. Skips earn zero. Saturday inputs are index below 75, mean of three Phase 27 funding settlements ≤0.01%, rising futures open interest between 01 and 23 UTC, or account long/short ratio ≤1.5 at 23 UTC. Futures provide context only. Historical publication times are unverified. The 95% interval uses 3,000 circular four-week block samples with ≥40 pairs and ≥5 observations per arm. Reused data and multiple comparisons limit inference.
* Phase 33 depth and flow samples cover up to seven days. Every sixth observation tests a 1,000 USDT entry one sample later and exit five samples after entry. Walk both books and apply 0.10% each side. Stress multiplies fees or assumed weekly costs by 1.5. Differences are percentage points per matched opportunity. Empty inputs are unavailable. A filter taking zero trades has no win rate.
* Phase 34 timely news only. Group arrivals within 120 minutes of the first. Exclude the receipt minute and require complete 60-minute windows before, after and one day earlier at the post-event time. Use 0.15% per side. Range is high minus low divided by opening price. Observations cannot establish causation or identify safe trading times.

## Phase 46 · Trade or cash

Open [Trade or cash](http://127.0.0.1:8791/?hub36#46). Offline replay uses the Phase 38 BTCUSDT CSV and checksum-verified Phase 17/18 Binance Spot archives listed in data/phase18/archive.json. Run `python -m server.phase46` in the project environment to rebuild data/phase46/replay.json. Both 2022-07 to 2024-06 and 2024-07 to 2025-07 are reused history. Trades crossing the boundaries are omitted. Earlier bars provide warm-up only.

Compare cash, daily round trips, positive seven-day trend, and that trend plus either low volatility or positive USDT taker flow from 10:00 to 11:00 UTC. Compare the mean squared hourly log return over 24 vs 168 hours. Use 169 closed hourly prices up to 11:00, leave one hour, then use 12:00 UTC opens 24 hours apart. Every entry and exit costs 0.15% or 0.225% under stress. Even consecutive positions pay both costs. Compound across matched dates only, skipping gaps for all strategies. Drawdown uses daily endpoints. Paired mean differences use 5,000 seven-day circular block bootstrap samples. Regime breakdowns are descriptive.

Phase 28 checks the separate data/phase46/observations.sqlite every 15 minutes without a browser. On first startup the protocol and rule digest lock. The first of 180 entries is noon UTC the following day. Keep Phase 18 running especially around 10:00–11:00 UTC. Each sample requires 60 timely one-minute observations and complete hourly inputs. Hourly history may be recovered. This is a prospective replay with no live fills. The dashboard hides returns until the final exit bar has closed plus one day for collection. The first successful evaluation then persists once. The lock is application-level, not encryption. Keep the ledger intact across restarts. No automatic promotion. Require ≥162 complete days, ≥50 trades, both lower 95% bounds above zero vs daily and trend, higher stressed mean than all alternatives, and no worse drawdown than daily. Missing evidence cannot pass.

## Phase 47 · Holding periods

Open [Holding periods](http://127.0.0.1:8791/?hub36#47). Rebuild offline with `python -m server.phase47` using the Phase 46 historical prerequisites. Phase 28 only reads data/phase47/holding.json. No new worker, network calls, orders or access to the prospective study ledger.

Both historical panels reuse the same BTC dates and combined entries as Phase 46. The daily baseline exits after 24 hours even if immediately re-entering. The consecutive-signal variant holds exactly the same days and removes those repeated transactions. The trend variant stays invested until the first daily check with a nonpositive seven-day return, even when volatility or flow would block a new entry. Cash earns zero. Buy and hold spans each uninterrupted segment. Missing dates break all positions at the last matched endpoint, an offline convention that cannot model fills during outages.

Simulated capital starts at 10,000 USDT per panel. Charge 0.15% each side, or 0.225% in the stress replay. Daily values reserve the sale cost for liquidation. Drawdown uses these daily values. Costs sum actual simulated transaction charges on varying balances. Gross compounds separately without fees. Paired intervals compare mean daily liquidation returns using 5,000 circular seven-day block resamples. These descriptive intervals are unadjusted for multiple comparisons. Historical evidence alone does not authorize any promotion.

## Phase 48 · BTC exit rules

Open [BTC exit rules](http://127.0.0.1:8791/?hub36#48). Run `python -m server.phase48` offline with Phase 47 historical inputs. Phase 28 reads data/phase48/exits.json. The replay checks the seven-day rule and passive baseline against Phase 47 accounting before saving. No prospective ledger access, new services, network calls or orders.

All five active policies use Phase 46 combined entries at 12:00 UTC. A held trend position exits when the return over 7, 14 or 28 days through 11:00 UTC is nonpositive, skipping re-entry that day. The other policies trail the highest price since entry by 8% or three times the simple average of 14 hourly true ranges. Initial ATR ends at 11:00 UTC. Stops never loosen. Each bar tests the previous stop before its high and ATR can update the next bar's level. If touched, use the lower of stop and opening price. A stopped position waits for the next daily decision. These are OHLC simulations with uncertain fills.

Use complete matched days and close at each segment end. Start each panel with 10,000 simulated USDT, charging 0.15% per side or 0.225% under stress. Drawdown uses daily liquidation values. Up and down capture divide summed daily returns by the corresponding passive sums on positive and negative passive days. Daily mean differences vs passive use 5,000 circular seven-day bootstrap draws. Reused data, multiple comparisons without adjustment and simplified fills limit inference. No automatic promotion.

## Phase 49 · BTC allocations

Open [BTC allocations](http://127.0.0.1:8791/?hub36#49). Rebuild offline with `python -m server.phase49` using the Phase 48 historical inputs. Phase 28 reads data/phase49/allocation.json. Select a period and split, then move the pointer or date slider to compare daily liquidation values against passive BTC and the 70% BTC / 30% cash control. No new service, subscription, prospective data access or orders.

Start each period with 10,000 simulated USDT. The primary split puts 70% in passive BTC and 30% in the Phase 48 14-day exit strategy using Phase 46 entries. Compare 100%, 90%, 70%, 50%, 30% and 0% initial passive weights. Cash earns zero. Capital compounds independently without transfers. Ending core share measures the passive sleeve's share of total value, not total BTC exposure. Both sleeves can hold BTC at the same time. With no rebalancing, net return is a weighted average of the two endpoints. Drawdown is calculated on the combined daily path.

Use matched days and close at segment boundaries. Missing periods break the graph and exclude rolling 30-day windows crossing them. Positive and negative capture follow Phase 48. Costs per side are 0.15% or 0.225% under stress. These panels reuse history already examined when choosing the rule. They cannot establish out-of-sample performance.

## Phase 50 · Dynamic BTC

Open [Dynamic BTC](http://127.0.0.1:8791/?hub36#50). To rebuild offline run `python -m server.phase50` with the Phase 48 historical inputs. Phase 28 reads data/phase50/dynamic.json. Switch periods or charts and use the date slider to inspect a historical decision, BTC weight and next-day liquidation value. No new service, prospective data access or orders.

At 12:00 UTC use 7, 14 and 28-day returns through 11:00 UTC in that order. Positive is + and zero or below is −. Target weights are 100% for +++, 70% for +−+ or −++, 40% for −+− or −−+, 50% for +−− or ++− and zero for −−−. Starting in cash, adjust at most 25 percentage points per day. Ignore differences below five points. The zero target overrides both limits. Calculate units to achieve the bounded weight after costs. Charge only on traded notional at 0.15% or 0.225% under stress. Uninvested cash earns zero.

Compare with the three Phase 49 references, each starting with 10,000 simulated USDT. Daily valuations reserve liquidation costs. Segment endings force a sale included in transaction counts. The chart shows the opening adjustment and next-day value. Gaps break curves and rolling 30-day windows. Capture uses summed returns on matched positive and negative benchmark days. Reused historical data limits inference. No automatic changes to existing experiments.

## Phase 51 · Cross-asset tests

Open [Cross-asset tests](http://127.0.0.1:8791/?hub36#51). With Phase 48 inputs and BNB Phase 38 monthly archives available, run `python -m server.archive51` to register the design and cache 66 public Binance Spot monthly files and checksums for BTC, XRP and LTC. Respect provider cooldowns. Run `python -m server.phase51` offline to create the local report once. Subsequent runs read the same data/phase51/transfer.json. Phase 28 only reads the report. No new service, prospective ledger access or trading.

The five policies are the Phase 48 seven-day and fourteen-day exits, 8% trailing stop, Phase 49 70/30 mix and Phase 50 dynamic rule, applied separately to each coin using its own inputs. Reused data covers July 2022 through July 2025 as one panel without resetting in 2024. The additional asset test spans February 2019 through October 2020 with January warm-up. XRP and LTC were outside the BTC rule selection. BTC history overlaps Phase 28. Earlier dates, convenience sampling and survivorship bias limit inference. This is not a prospective test.

Each 10,000 USDT run pairs complete asset and BTC dates. Gaps force liquidation at segment ends and re-entry only under the original rules. Passive comparisons hold across the same segments. Missing windows can strongly change results. Regimes use each coin's 28-day return through 11:00 UTC before noon decisions, with bull ≥10%, bear ≤−10%, otherwise sideways. Select any cell to see matched daily means and rejection reasons. Raw BTC comparisons do not isolate market beta or prove skill.

Require ≥90% coverage on each coin, positive performance above holding that coin at both 0.15% and 0.225% per side, and drawdown ≤30% and no worse than holding. On both additional assets require daily mean excess lower bounds above zero against both the asset and BTC. Use 10,000 circular 28-day block resamples with missing days weighted zero, one-sided Bonferroni tail 0.05/20 across five policies, two assets and two benchmarks. This adjustment excludes earlier research trials. Eligibility only permits separate paper review. No rule passed or was activated.

## Phase 52 · Return stability

Open [Return stability](http://127.0.0.1:8791/?hub36#52). Keep the Phase 51 report and source archives. Run `python -m server.archive52` to register the design and verify the public Binance Spot archives for ONT and RVN. Respect provider cooldowns. Run `python -m server.phase52` for the one-time offline evaluation. Phase 28 reads data/phase52/stability.json. No new services, orders or access to prospective ledgers.

Select an asset and sizing rule. The original Phase 50 policy must reproduce Phase 51 dynamic net, stressed return, drawdown and matched days for all six previous assets. The new sizing rule caps each target at 0.40 divided by the sample standard deviation of the last 168 hourly log returns multiplied by √8760, ending at 11:00 UTC before the noon decision. Apply the original deadband, daily step and downtrend exit afterward. The actual weight may exceed the target. Costs remain 0.15% per side and 0.225% under stress.

Each uninterrupted exposure from cash back to cash counts once. All partial adjustments belong to that episode. Top-three share uses the sum of winning percentage returns before compounding. Removing the three largest positive episodes recomputes compound return with their returns set to zero. Calendar halves split the daily observations at the midpoint. Drawdowns use daily liquidation marks. Missing dates split positions. Regime relative returns divide strategy by passive wealth compounded on matching days and subtract one. These comparisons cannot prove causality.

ONT and RVN are separate assets on overlapping historical dates from July 2023 to July 2025. Both require ≥90% coverage, improvement in drawdown to ≤30%, positive net without the best three, and outperformance of both original and passive portfolios at both costs. Require positive lower bounds for paired daily differences vs both using the Phase 51 procedure (10,000 circular 28-day resamples, one-sided 0.25% quantile). No automatic promotion. Selection bias and earlier choices limit inference.

## Phase 53 · Re-entry after moving to cash

Open [Re-entry study](http://127.0.0.1:8791/?hub36#53). Keep the Phase 52 report and historical inputs. Run `python -m server.phase53` offline once. The Phase 28 dashboard only reads data/phase53/reentry.json. Select a coin, switch methods and expand the individual windows. No new network feeds, orders or access to prospective studies.

The baseline reproduces Phase 52 volatility sizing on all eight assets. Following an actual sale to cash, wait at least one daily decision. While the downtrend continues, try at most once. Price must close above the 24-hour simple moving average and its close 24 hours earlier. The primary confirmed variant also requires higher base volume over 24 hours than the average of the preceding six days and positive net taker flow in the latest closed hour. Use data through 11:00 UTC for noon decisions. Target 10%, then 20% after a later close exceeds the signal close. Exit on a close at or below the average. Normal allocation resumes when the downtrend ends. Retain Phase 52 volatility limits, step sizes and trading costs (0.15% per side or 0.225% in stress).

An early window ends at the first exit or normal decision, marked at liquidation value. Gaps reset the policy. Exclude incomplete windows from event metrics but include all matched days in portfolio results. Subsequent changes to exposure can also affect total returns. Dates overlap across coins. Reused panels provide exploratory evidence only. Require ≥90% coverage, ≥30 completed windows per asset, positive net above baseline at both costs, no deeper drawdown and a positive paired daily lower bound (Phase 51 procedure, 10,000 circular 28-day block resamples, 0.25% lower quantile). The confirmed variant must pass on all eight assets. No automatic promotion.

## Phase 54 · ML screening and per-asset tiers

Open [ML screening](http://127.0.0.1:8791/?hub36#54). Keep the Phase 53 report and archives. Install the free optional dependencies with `python -m pip install -r requirements-ml.txt` in the project environment. Run `python -m server.phase54` once offline. Phase 28 reads data/phase54/screen.json. No paid service, orders, automatic promotion or changes to existing studies.

The Phase 53 price signal proposes one early entry per downtrend. The label is a positive net completed early window. Exclude censored windows. Pool eight assets, using only windows ending more than one day before each January cutoff. Fit standardization on each training set for regularized logistic regression. Compare shallow gradient boosting on the same six features (24-hour momentum and distance from average, realized volatility, volume confirmation, buying pressure and calm flag). Use a fixed 0.50 score threshold without tuning on the evaluation years. Scores are uncalibrated. Retrain annually for 2023–2025, replay continuously from January 2023 through July 2025, starting ONT/RVN in July 2023. XRP/LTC are training only. Reused historical dates limit inference. Returns include normal trading outside the filtered windows. A model accepting zero entries can still show a portfolio gain.

Phase 53 rules use full original dates vs Phase 52. Model tiers compare against unfiltered price entries on the shorter replay. Trial requires 10 complete windows, positive net and no worse drawdown than the reference. Candidate adds 30 windows and outperformance at both costs with positive stressed return. Validation requires 100 windows, positive paired bootstrap lower bound and independent passing forward evidence. This historical report cannot grant validation. Phase 53 strict decisions remain intact.

## Phase 55 · 48-asset daily rebound study

Open [48-asset study](http://127.0.0.1:8791/?hub36#55). Keep the 40 Phase 26 development histories in the Phase 24 database. Install the free optional ML dependencies with `python -m pip install -r requirements-ml.txt`. Run `python -m server.archive55` to register the design and cache eight public Binance daily histories, respecting cooldowns. Run `python -m server.phase55` once offline. Phase 28 reads data/phase55/pooled.json. No new services, orders or changes to existing studies.

This is a separate daily experiment. A positive one-day return with nonpositive 7, 14 and 28-day returns creates an opportunity. Require 32 complete days including the outcome. Leave a full day after the signal close, enter at open and exit at the next open. Charge 0.15% per side, stressed to 0.225%. Net positive is a win. Return horizons, volatility, taker imbalance, relative volume and close location use only closed bars. Skip incomplete windows.

Train regularized logistic regression with training-only standardization and shallow gradient boosting on 2021–22. Fit sigmoid calibration in January–June 2023. In July–December 2023 choose the highest net return per opportunity from five thresholds (40–60% by 5 points, ≥100 accepted, ties prefer higher). Purge spanning labels and leave one day before each boundary. The January 2024–July 2025 test reserves ANKR, CELR, CVC, DGB, NKN, SC, SKL and DUSK. These symbols are separate from fitting. Other research has used overlapping market dates.

Compare Brier and ten-bin expected calibration error against the training win-rate constant. Per-opportunity returns assign zero to skips. Per-trade returns exclude them. These equal-size comparisons do not model a shared portfolio. Simultaneous signals, asset selection and repeated market history limit inference. Do not retune on this test.

## Phase 56 · Weekly strategy screen

From the repository root with the project environment active, use the existing Phase 24 archive (build with `python -m server.archive24` if missing), run `python -m server.archive56` for public Binance daily candles, then `python -m server.phase56` once. Open [Six strategies](http://127.0.0.1:8791/?hub36#56). The API only reads the cached study. Missing reports are unavailable. No order path, retraining or promotion.

The 40-asset screen (Apr 2021–Dec 2023) and disjoint eight-asset check (Jan 2024–Jul 2025) use Sunday UTC closes, one day of delay and Tuesday open to next Tuesday open. See the dashboard for all six fixed rules. Weekly equal capital slots remain cash for skipped or incomplete windows. Full round trips every week include 15 or 22.5 bp per side. Weekly drawdown can understate intraperiod losses.

Both panels require 90% coverage, 50 entries, positive halves and stressed net, beating unfiltered weekly buying under both costs, drawdown ≤30% and positive weekly mean lower bounds vs cash and unfiltered. Paired circular four-week blocks preserve simultaneous asset moves (10,000 draws, one-sided 0.05/24 within this study). Asset selection can introduce survivorship bias. Dates and symbols change together. This is historical screening only.

## Phase 57 · BTC regimes

Run `python -m server.archive57` then `python -m server.phase57` from the root in the project environment. Open [BTC regimes](http://127.0.0.1:8791/?hub36#57). The first command fetches public Binance daily history. The second stores a one-time comparison. The API reads local results only.

Phase 56 mean reversion and breakout rules, costs, timing and gates are unchanged. Compare 12 older assets (Jan 2020–Mar 2021) with 24 assets outside Phase 56 (2022–23 and Jan 2024–Jul 2025). BTC Sunday 28-day return above +5% defines up and below −5% defines down. Other weeks are sideways. Each strategy runs unfiltered and within each regime against buying all eligible assets in matching weeks. Keep other weeks as cash for chronological halves and block sampling. Adjust the lower tail to 0.05/48 for 2 rules × 4 conditions × 3 windows × 2 benchmarks. Active weeks count clustered entries once. Different assets, short histories, correlated trades and survivorship bias limit inference. No ML, orders or automatic promotion.

## Phase 58 · Mean reversion diagnostics

After Phase 57, run `python -m server.phase58` in the project environment. [Reversion analysis](http://127.0.0.1:8791/?hub36#58) reads cached diagnostics. Replays must match Phase 57 before saving. Two separate filters skip three consecutive daily declines or require Sunday's close above the day's high-low midpoint. Original sizing and fees remain fixed. Positive contribution shares rank assets or entry weeks by net monetary gain using starting weekly equity. Omit up to three positive groups, keep those slots in cash and compound again. This sensitivity check uses hindsight.

Local `data/phase58/samples.json` groups prior entries by period. Only use `x` for inputs (1-day and 7-day returns, BTC 7-day return, population daily volatility over 14 days, close location from low to high with 0.5 for a flat day, three-decline flag). UTC millisecond observation, entry and exit times are metadata. `y` contains net and stressed outcomes and the positive-net label. Keep weeks together, purge overlapping labels, embargo seven days between periods and fit transformations only on training data. All windows have already been examined. Reserve fresh evidence for confirmation. No training, orders or promotion.

## Phase 59 · Weekly ML

With Phase 24 and 57 archives present, run `python -m server.archive59` to add public Binance daily history and `python -m server.phase59` to lock results. [Weekly ML](http://127.0.0.1:8791/?hub36#59) reads cached results only. No order access or automatic deployment.

Train on available Phase 58-style entries in 2019–22 (6 then 12 then 40 then 64 eligible assets), choose thresholds in 2023, and evaluate once on 24 disjoint assets in Jan 2024–Jul 2025. Dates have been studied on other assets. Membership and listing history can bias the result. Group by entry week and leave at least seven days between label completion and the next split's observations. Fit scaling and classifiers only on training data, weighting each active week equally. Logistic regression and shallow gradient boosting each try five cutoffs from 0.40 to 0.60 by 0.05, maximizing validation net return with at least 30 entries over five weeks. No qualifying cutoff means no entries.

Compare to all eligible reversion signals under Phase 56 costs and gates, using a one-sided 0.05/4 lower tail for two models and two benchmarks. Brier uses all signals and a constant train win rate reference. Average pairwise weekly signal correlation includes quiet weeks and excludes unavailable observations and undefined pairs. The study is exploratory.

## Phase 60 · Five prospective paper books

[Forward portfolios](http://127.0.0.1:8791/?hub36#60) runs inside the Phase 28 loopback service. Keep that service, the computer and internet running. Existing Phase 28 login startup includes the worker. No browser or ChatGPT session required. Install the Phase 24, 57 and 59 archives first. At startup the worker reproduces Phase 59 training and validation, without reading test outcomes. Both ML filters failed Phase 59 gates. This is a separate research experiment only.

Each SQLite book starts with 10,000 simulated USDT. A accepts weekly mean reversion signals across the 24 Phase 59 test symbols. B and C filter at logistic 0.40 and boosting 0.45. Each signal uses 1/24 of available round capital. D scales A proportionally to cap aggregate entries at 25%. E buys BTC once, in the first eligible round. No substitution for unavailable symbols.

Sunday UTC closes are evaluated on Monday from 07:01 Bangkok time or at next startup. Tuesday entries are allowed from 07:00 until midnight Bangkok time to accommodate afternoon logins. This differs from historical exact opens. A–D exit from the following Tuesday 07:00, potentially late after outages. No historical fills. Fresh eligible Binance Spot WebSocket bids and asks with sufficient size are required. Entries wait at least 250 ms past the later of plan readiness and scheduled open. Cost is 0.15% per side including simulated fees and slippage, plus observed spread. Open marks use bid before future exit costs. Separate portfolios do not consume one another's liquidity.

Create an empty `data/phase60/PAUSE` file to stop all Phase 60 fills including exits. Remove it to resume. SQLite records and plans persist under `data/phase60`. Offline intervals cannot be replayed as forward trades.

## Phase 61 · Scanner evidence

Run `python -m server.archive61`, then `python -m server.phase61`, then `npm run build` from web. The second command exports only the local coefficients and summary to ignored web/public/scanner61.json. Missing reports disable ML. Refresh [Master orders](http://127.0.0.1:8778/) and select 5m, 15m, 1h, 4h or 1d. Only 15m and 1h have the existing background observation ledger. Extra frames are scanner previews. Nothing places orders or modifies Phase 60.

Ten logistic regressions pool BTC, ETH and SOL by side and interval. Closed-candle inputs include zone, RSI, relative stop, directional body and distance. Train 2024, sigmoid calibration Jan–Mar 2025, retrospective evaluation Apr–Jul 2025, eight-hour embargo. Public Binance minutes model a directional engulfing confirmation inside the plan window (1m on 5m setups, 5m elsewhere), next minute open within half a risk unit, risk above round-trip costs, one ATR stop, protection at 1R, 2R target and eight-hour timeout. Stop first on ambiguous bars. The net breakeven calculation was corrected and the same test repeated. These are previously studied periods and candle proxies, without order-book liquidity, actual spreads or gap slippage. 0.15% assumed per side. Returns average overlapping examples, not portfolio returns.

Show conditional estimates only with at least 50 test cases, Brier below the training-rate reference, calibration error ≤0.05 and ≥30 cases in the score bin with calibration gap ≤0.05. Simulation eligibility also requires ≥50 selections at 60% and a positive adjusted weekly-block lower bound, current checks and a confirming candle. No model passed the selection gates. SELL is downside research only.

## Phase 62 · Five-interval comparison

Run `python -m server.archive61` if the verified minute archives are absent, then `python -m server.research62` before launching Phase 28. Build web as usual. Open [Five-interval comparison](http://127.0.0.1:8791/?hub36#62) or use the link on the scanner. Phase 28 starts a separate collector with its existing login startup. Keep the Phase 15 candle service running. This collector reads closed Binance Spot bars from data/phase15.sqlite3 in read-only mode, receives independent Binance public WebSocket quotes and writes only its own observations under data/phase62. Create data/phase62/PAUSE to suspend collection and remove it to resume. Pausing, restarting or losing quote coverage interrupts open examples. No catch-up trades or broker calls.

BTC, ETH and SOL each use 5m, 15m, 1h, 4h and 1d. The reference reproduces Phase 61 zone rules without ML selection. The alternative buys below SMA20 minus two population standard deviations or models downside above the upper band. It targets the mean frozen at signal time. Both use 1 ATR risk and an eight-hour limit. The live collector checks each minute, needs contiguous data for confirmation and accepts only new signals within 30 seconds of close. It waits at least 250 ms for fills and uses fresh eligible bid/ask with size for 100 USDT per independent example. SELL is hypothetical. Both legs cost 0.15% each, with observed spread additionally reflected live. No portfolio allocation or automatic promotion.

Historical comparisons use the same April–July 2025 data studied in Phase 61, with minute candles, assumed fills and stop-first collision handling. Live samples may differ due to gaps, indicator warm-up, latency, liquidity and spread. Means are per completed example. Trades can overlap and are correlated. Interrupted observations are counted separately and exclusion can introduce bias.

## Phase 63 · 4h BUY exit comparison

With the Phase 25 and Phase 61 archives present (otherwise run `python -m server.history25` and `python -m server.archive61`), run `python -m server.archive63` for six additional Binance 15-minute archives by asset. Then run `python -m server.phase63` and build from web. [4h exits](http://127.0.0.1:8791/?hub36#63) reads a local aggregate exported to web/public/exits63.json. Repeating the command reads cached results. No collector restart, automatic deployment or orders.

Select by mean stressed return across BTC, ETH, BNB, LTC, SOL and XRP (Aug 2023–Jul 2024), then check ADA, DOGE, AVAX, LINK, DOT and NEAR (Aug 2024–Mar 2025). The windows precede the original Phase 62 evaluation but other studies have used related history. Both assets and dates change. The four exits share a 4h close below SMA20 minus two population standard deviations, next-open entry, normal-cost eligibility and raw ATR14. Compare stops at 1 or 1.5 ATR with targets at the signal mean or twice the risk. Use 15-minute candles, adverse gap opens, stop-first collisions, an eight-hour timeout and 0.15% or 0.225% per side. Coarser than Phase 62 minute replay. No actual bid/ask or depth.

Only the preselected exit is assessed against cash and the original 1 ATR mean target using paired seven-day blocks, 10,000 draws and a 0.025 one-sided tail at stressed costs. Both bounds must be positive alongside 50 examples, 20 entry days and positive normal returns in each half. The BTC regime is based on the previous 42 closed four-hour bars (±5%). Subgroup results are descriptive. Trades can overlap and are not a portfolio.

## Phase 64 · Market regime filters

Run `python -m server.archive64` for free checksum-verified public Binance history, then `python -m server.phase64` and build web. [Regime filters](http://127.0.0.1:8791/?hub36#64) reads local aggregates in web/public/filters64.json. Results are cached. No restart, trading, or changes to ongoing collectors.

Both asset panels and dates differ from Phase 63. Evaluate May–Aug 2022 and Nov 2022–Feb 2023 independently, with six assets each and BTC for context. Use one month of warm-up and restart indicators at gaps. Keep the Phase 63 4h BUY rule, 1.5 ATR stop, frozen SMA20 exit, eight-hour limit, stop-first 15-minute paths and costs of 0.15% or 0.225% per side. Compare every signal with four fixed filters. BTC must move more than 5% in either direction over seven days. Asset Wilder ADX14 must be at least 25. High volatility requires 42-bar population return standard deviation above its preceding 84-bar median. The combined filter requires all three.

Each skipped signal earns zero per opportunity. Per-trade means are conditional on entry. Require at least 50 entries across 20 entry dates, positive net in both halves, and positive stressed lower bounds vs cash and unfiltered in each panel. Joint circular seven-day resampling uses 10,000 draws and a one-sided 0.05/16 tail. Overlapping examples are not portfolio returns. Changing assets and dates together limits attribution and earlier studies may have examined the same periods.

## Phase 65 · Momentum portfolios vs BTC

With the local Binance daily archives from Phases 24 and 57 (python -m server.archive24 and python -m server.archive57), run `python -m server.phase65` at the root and `npm run build` in web. Open [the report](http://127.0.0.1:8791/?hub36#65). Select a panel and a lookback/rebalance pair to inspect daily equity and holdings. The local static export reuses data/phase65/results.json. No orders or background jobs.

Start with 10,000 USDT. Rank positive 7/30/90-day returns above BTC with median daily quote volume ≥1M USDT over 30 days. Leave one full UTC day after the signal candle, then trade at the daily open every 7/14/30 days. Allocate one third per top asset, leave spare slots in cash. Charge 0.15% per side on turnover including liquidation, stress at 0.225%. Compare with cash and BTC held over identical dates.

★ marks highest stressed development return (39 assets, May 2021–Dec 2023). Validate on 24 different assets Feb 2024–Jul 2025. Each panel requires gains in both halves, positive stressed return, beating BTC at both costs, daily drawdown ≤30% and positive stressed lower bounds against cash and BTC (paired circular 30-day blocks of daily log growth, 10,000 draws, lower tail 0.05/36). No variants passed. Prior studies used these histories. Asset availability can bias selection and both dates and assets change together.

## Phase 66 · Portfolio risk controls

With the same local archives as Phase 65, run `python -m server.phase66` at the root and `npm run build` in web. Open [Phase 66](http://127.0.0.1:8791/?hub36#66). The read-only replay uses the original 30/14 portfolio, dates, full-day signal gap, costs and benchmarks. Results and the static export stay local. No trading worker changes.

Compare three rules separately and together at scheduled rebalances only. Hold cash unless BTC closes above SMA50. Cap each target at 15%. Multiply each capped weight by min(1, 2% / sample standard deviation of 30 daily simple returns). Unallocated funds stay in cash. Weights can drift between dates. The average invested share equally weights rebalance dates, including cash rounds.

Require the Phase 65 checks and lower maximum drawdown than the original in both panels. The same conservative 0.05/36 tail is retained. All four variants failed. The histories have already been examined and lower exposure can reduce losses without improving asset selection.

## Phase 67 · Decision desk and BTC/ETH study

Open [Decision desk](http://127.0.0.1:8791/?hub36#67) with the hub and Phase 35 running. The page uses the local planner on port 8798. Select BTC, ETH or SOL to see the market state, blockers, hypothetical levels and size on 10,000 USDT. HOLD and WAIT_CONFIRM are observations only. Paused or unavailable scans hide levels. Each scan expires independently at the earliest depth, plan or five-second age limit. Counts and net P&L use completed Phase 35 observations pooled across symbols of the same style and ten-point score band. Interrupted observations are separate. The 30-plan notice flags sparse data. Scores and sample counts do not establish win probability.

For the separate offline comparison, use the local Phase 24 daily and Phase 61 checksum-verified minute archives (`python -m server.archive24`, `python -m server.archive61` if missing). Run `python -m server.phase67` in the root then `npm run build` in web. No new service, model promotion or trading integration. Results are stored locally in data/phase67 and web/public/rotation67.json.

Reuse Phase 65 dates and costs. Every 14 days after a full UTC day gap, target 25% in the stronger positive 30-day performer when BTC closes above SMA50, otherwise cash. BTC wins ties. Compare with 12.5% each on identical active dates and 12.5% each every round. Target exposure matches at rebalance only. Full BTC and cash provide context. Include liquidation and 0.15% per side on turnover, stressed at 0.225%. Each period needs positive halves and stressed return, daily drawdown ≤30%, higher net returns than both splits and cash at both costs and positive stressed lower bounds vs all three (10,000 paired circular 30-day block resamples, tail 0.05/36). Selection lagged the matched split in both periods. These previously studied histories cannot validate live planner signals.

## Phase 68 · Outcomes by asset and volatility allocation

Open [Decision desk by asset](http://127.0.0.1:8791/?hub36#68) with the hub and Phase 35 running. Select BTC, ETH or SOL, then filter by 15m, 1h or 4h and market state. Match latest scan copies the current filter values once. Phase 35 already logs observations locally with the browser closed. The table reads the full journal and refreshes on changes. Older running services return standard pages until the next normal start enables compact reads. No restart or database migration is needed.

Groups use the original plan's interval and market state, across all scores. Wins are positive net results divided by all closed plans with valid P&L, including break-even results. Pending, skipped, interrupted and invalid outcomes are separate. A dash means no valid closed results. Fewer than 30 closes is a sparse sample warning. The Phase 67 pooled style and score summary remains separate.

Use the Phase 67 archives, run `python -m server.phase68` from the root, then `npm run build` in web. The study keeps Phase 67's 14-day schedule, full UTC day gap, active dates, costs and 25% allocation. Split the invested portion by inverse 30-day daily return volatility, limiting each share to 25–75% and splitting evenly if both volatilities are zero. Hold cash otherwise. Require the Phase 67 checks against cash, both split controls and single selection. The new mix lagged the matched split in both reused periods. This research never changes live plans or places orders.

## Phase 69 · Skipped plan audit

Open [Skipped plan audit](http://127.0.0.1:8791/?hub36#69). With a Phase 35 journal present, run `python -m server.phase69` at the root and `npm run build` in web to publish a local snapshot. Optional `python -m server.phase69 --recover` requests missing closed Binance spot minutes within local coverage using the bounded recovery client and a separate cache. The normal task reads only local Phase 35 data and existing Phase 15 and 69 recovery bars. After the next normal Phase 35 start the server refreshes the report every 15 minutes. Until then the page uses the exported snapshot. Check its timestamp. Restarting Phase 35 interrupts open observations.

Recorded states and ever-entered counts come from the original journal. For each plan the replay ignores confirmation, depth and blockers, starting at the next full minute. Enter only on an open inside the frozen zone before expiry. A prior stop or TP2 touch cancels. Use the original units, stop and TP3, adverse gap opens, stop first on ambiguous bars and trail from the next bar after TP1. Time limits are 3 hours capped at Thai midnight, 7 days or 30 days. Charge 0.10% fee and 0.05% slippage each side. Missing bars stop evaluation. Unfinished and missing paths never count as closed.

The summary covers HOLD plans only. Compare sole vs overlapping reasons and all signals vs the first non-overlapping entry per symbol within each group. Unresolved entries block further entries in that group. Groups share observations. Totals are hypothetical USDT sums, without a shared capital limit. They do not establish attainable profit or the causal effect of removing a rule. No thresholds or execution logic change.

## Phase 70 · Intraday entries and exits

Use the local checksum-verified Binance minute archive from Phase 61 (run `python -m server.archive61` if missing). Run `python -m server.phase70` from the repository root, then `npm run build` in web. Open [Entry and exit tests](http://127.0.0.1:8791/?hub36#70) with the hub and Phase 35 running. Switch periods or expand a symbol. Protocol, frozen selection and cached report stay in data/phase70. The static export is local. No live rule or order changes.

BTC, ETH and SOL each get one opportunity every four hours from 01 UTC. Use 225 prior minutes to form 15 completed 15-minute candles, mean true range over 14 bars and three-hour extremes. Exclude incomplete windows and the last slot crossing each cutoff. Enter on an open in the 0.15 ATR zone below the planned level in minutes 1–59. Cancel on a prior stop or target touch (TP2 for the original). Hold at most 180 minutes. Stop wins an ambiguous bar. Use the open through gaps. Per plan cap estimated loss at 50 USDT and initial cost at 2,500 on 10,000 reference capital.

Compare the Phase 35 range price rule (1.5 ATR stop, net TP2 ratio ≥1.25, TP3 exit, trail after TP1) with 16 fixed exits. Entries use support plus 0.5 ATR capped at close or close minus 0.5 ATR above support. Stop 1.5 ATR below entry or 0.25 ATR under support. Target resistance subject to net ratio ≥1.25 or 1.5/2/3 times planned net risk. Charge 0.10% fee and 0.05% slippage per side. Stress both by 50% on identical trades. No historical news, depth, confirmation or live fill assumptions.

Choose highest stressed USDT per complete asset slot (skips count zero) among methods with ≥50 fills on ≥20 days from Jan 2–Dec 31 2024. Freeze before evaluating only that method and reference Jan–Jul 2025. Each period needs those counts, ≥99% coverage, positive halves and positive stressed lower bounds against cash and reference (10,000 paired seven-day circular block draws, tail 0.05/32). Earlier research used these periods. The selected rule failed. Means are diagnostic and do not represent portfolio returns.

## Phase 71 · Buying pressure and price patterns

Use the local Phase 61 checksum-verified Binance Spot archive (`python -m server.archive61` if missing). Run `python -m server.phase71` at the root, then `npm run build` in web. Open [Phase 71](http://127.0.0.1:8791/?hub36#71) with the hub and Phase 35 running. Select a row for asset, Thai entry time and 24-hour market regime breakdowns. The last table shows prior-hour medians grouped by subsequent gross returns of at least +1%, at most −1%, or between. These are descriptive statistics. No order path or live rules change.

For BTC, ETH and SOL use completed UTC hours. Breakout closes above the previous 24 highs. Pullback requires a 24-hour return above 1%, hourly return ≤−0.3% and close above the preceding 24-hour mean. Reversion closes more than two population standard deviations below that mean. Compare price alone, hourly volume ≥1.5× the preceding 24-hour median, and the same volume condition with taker buy volume ≥55% of total base volume. Skip incomplete windows. Wait one full minute after the signal then compare opens 60 minutes apart. Long-only, no compounding. Fees 0.10% and slippage 0.05% each side, both increased by 50% under stress. No historical order book or fill guarantees.

Freeze the highest stressed mean among rules with ≥50 observations on ≥20 days from Jan 3–Dec 31 2024 before evaluating the nine fixed rules Jan–Jul 2025. Require the same counts, ≥99% coverage, positive net halves and positive stressed lower bounds vs cash and all hourly returns in each period. Use 10,000 paired circular seven-day block draws across assets, lower tail 0.05/36. No rule passed. Subgroups are exploratory and dates have been used in previous research. Protocol, selection and cached results stay in data/phase71. The generated web/public/study71.json is excluded from Git.

## Phase 72 · Holding periods and price excursions

Use the local Phase 61 Binance minute archive (`python -m server.archive61` if missing). Run `python -m server.phase72` at the root and `npm run build` in web. Open [Holding periods](http://127.0.0.1:8791/?hub36#72) with the hub and Phase 35 running. Select a cell to inspect the holding period, per-asset results, excursion medians and extremes. Results are local and cached under data/phase72. The report never changes live signals.

Compare all nine Phase 71 signals at 1, 4, 12, 24, 72 and 168 hours. Use the same dates, one-minute entry delay and costs as Phase 71. Require a complete seven-day path entirely inside each period, even for shorter holds. Exit at the scheduled open, with no stop, compounding or capital allocation. Measure the high and low relative to entry before costs, including the exit open but excluding later prices. These extremes are unknowable at entry.

Main results take the first available entry per asset, signal and horizon until exit. Compare to holding the same entries one hour. The all-signals column allows overlap across the common starts. The all-starts benchmark enters every eligible hour at the specified horizon. Averages are per trade, not portfolio returns. Select the highest stressed mean among 45 longer holds with ≥50 trades across ≥20 dates in 2024, freeze it and evaluate the preset grid Jan–Jul 2025. Both periods require those counts, ≥99% coverage, positive net halves and positive stressed lower bounds vs cash, one hour and all starts. Use 20,000 paired circular 14-day block draws, tail 0.05/270. No combination passed. These periods were previously studied.

## Phase 73 · Seven-day swing portfolio

Use the Phase 61 minute archives (`python -m server.archive61` if missing). From the repository root run `python -m server.archive73` to verify or download 18 public Binance Spot monthly files and their checksums, then `python -m server.phase73`. Run `npm run build` in web. Open [Seven-day swing portfolio](http://127.0.0.1:8791/?hub36#73) with the hub and Phase 35 running. Select a period and exit rule for the daily curve, attribution and trade log. Local archives, protocol and cached results in data/phase73 and the web export stay outside Git. No changes to live signals.

Each period and rule starts at 10,000 USDT shared across BTC, ETH and SOL. Use Phase 72 pullback-volume entries with complete seven-day paths and lock out re-entry for seven days even after an early sale. Allocate 25% of marked equity per entry including costs. Simultaneous entries use the same pre-entry equity. Each side costs 0.10% fee and 0.05% slippage, both raised by 50% under stress. Reinvest realized results. Drawdown uses minute-end equity, the graph uses daily closes. Displayed trade prices precede execution costs.

Compare seven-day hold with 3% or 5% stops, 3 × hourly ATR14 stop, 10% target, 5% stop plus 10% target, 5% trailing from entry or activated at +5% with a 5% initial stop. New highs adjust the stop from the next minute. Opening gaps use the open, ambiguous bars use stop first. Actual losses can exceed the stop. Peer means use the other two coins bought at identical times and held seven days. Different entry dates and small samples limit attribution.

Freeze the highest stressed portfolio return among early exits in 2024 before checking Jan–Jul 2025. Require both periods to have ≥50 entries over ≥20 dates, gains in both halves and under stress, drawdown ≤30% and positive stressed lower bounds vs cash and seven-day hold (20,000 paired circular 14-day draws of daily log growth, tail 0.05/28). No early exit passed. Both periods have been studied before. Q2 2022 and Q4 2023 are descriptive checks with the first two days reserved for signal history.

## Phase 74 · Adaptive portfolio

Use the existing Phase 61 and 73 archives (`python -m server.archive61` and `python -m server.archive73` if missing). Run `python -m server.archive74` at the root to freeze the protocol and verify or download the additional Q3 2022 and Q1 2023 public Binance Spot minute archives. Run `python -m server.phase74`, then `npm run build` in web. Open [Adaptive portfolio](http://127.0.0.1:8791/?hub36#74) with the hub and Phase 35 running. Select a period and chart reference. Filter the decision history to see entries or skips. Data, protocol and cached results stay local. No live signals or orders change.

Every period starts at 10,000 USDT. Use Phase 73 pullback-volume slots, one-minute delay, seven-day lockout per asset even after skipping, and identical simulated costs. Use 25 complete hourly BTC closes before the decision. If the sample standard deviation of 24 simple hourly returns reaches 1%, skip. Otherwise a 24-hour BTC gain ≥3% allocates 25% of equity for seven days with no stop. A gain ≥1% but <3% allocates 25% with a 5% stop. Between −1% and +1% allocate 12.5% with the same stop. Skip new entries at or below −1% or with missing regime data. Never change an open plan. A one-day rally can occur in a falling market.

Compare against seven-day hold, SL 5% on all slots and SL 5% with the adaptive dates and allocation percentages. Both main periods need ≥99% data coverage, no missing regimes, ≥50 trades on ≥20 dates, positive halves and stressed returns, drawdown ≤30% and positive stressed lower bounds against cash and all controls (20,000 paired circular 14-day samples, tail 0.05/28). The rule failed. These periods were studied before. The four supplemental quarters reserve the first two days for history. Incomplete price paths are excluded without imputation.

## Phase 75 · Multi-timeframe filters

With the Phase 24, 61, 73 and 74 archives present (run `python -m server.archiveNN` with each missing phase number), run `python -m server.archive75` to verify and cache 18 Binance Spot files for Q4 2022 and Q3 2023. Run `python -m server.phase75`, then `npm run build` in web. Open [Phase 75](http://127.0.0.1:8791/?hub36#75) with the hub and Phase 35 running. Keep data/phase75 and web/public/study75.json local.

Select a period and a comparison row to inspect the equity curve. The journal counts only the first rejection. Avoided losses and missed gains use original Phase 74 trade results, so their difference excludes subsequent changes in position sizes.

Keep Phase 74 hourly slots, allocation, costs and exits. Use only completed UTC candles. Skip when BTC closes below both its four-week average (Monday weeks) and its 20-day average on their respective timeframes. Next require the hourly close to be 0.5–5% below the highest high of the last six 4h bars. Finally require a positive 15m range and close at or above its midpoint.

Both reused primary periods require ≥99% coverage, no missing inputs at decisions, ≥50 trades on ≥20 days, positive halves and stressed returns, drawdown ≤30% and positive stressed lower bounds versus cash and Phase 74 (20,000 paired circular 14-day samples at 0.05/28). Six extra quarters are diagnostic only. In Jan–Jul 2025 the full rule earned 14.38% over 14 trades versus 23.00% over 60 originally. It failed the gate and remains offline.

## Phase 76 · Week and day replication

With the Phase 24 daily archive available (`python -m server.archive24`), run `python -m server.archive76` to register the protocol and verify 48 Binance Spot minute files. Run `python -m server.phase76`, then `npm run build` in web. Open [Phase 76](http://127.0.0.1:8791/?hub36#76) with the hub and Phase 35 running. Choose a portfolio for the chart and filter the journal by decision. Archives, locked protocol and report stay local. Repeat runs reuse the saved report.

From 5 Jan 2021 through 31 Mar 2022 UTC, compare Phase 74 with the Phase 75 week and day filter only. December 2020 supplies warm-up. Each portfolio starts with 10,000 simulated USDT once. Fees and slippage are 0.10% and 0.05% per side. Apply the Phase 75 gates to this one period. These dates are new to this comparison but overlap other research. No live trading changes.

The filter returned −5.72% versus −4.63% originally. Drawdown fell from 35.61% to 14.37%. Of 92 original entries, the trend rule removed 42 and incomplete warm-up removed four more despite 99.846% minute coverage. The remaining 46 trades failed the minimum count, both halves lost money and the stressed lower bounds versus cash and Phase 74 were negative. This does not establish a repeatable advantage.

## Phase 77 · Entry and exit timing

After generating the Phase 75 and 76 reports, keep their local archives and run `python -m server.phase77`, then `npm run build` under web. Open [Phase 77](http://127.0.0.1:8791/?hub36#77) with the hub and Phase 35 running. Select a portfolio, period, asset and journal filter. The offline replay verifies daily balances and entry counts across nine historical windows before writing web/public/study77.json locally. The 230 week and day trades are a subset of the 382 original entries.

Peak gain and worst dip are gross price moves while invested. In the sale minute only the open and simulated fill count. A trade was positive if a completed pre-sale minute close covered both sides of fees and slippage. This is a retrospective mark, not a guaranteed fill. Day 7 shows the no-stop alternative. The separate timing comparisons delay every entry by 60 minutes with a reset stop and the same deadline, or cap holding at 24 hours with earlier stops honored. Deltas are equally weighted net percentage points per trade, without portfolio compounding. These reused samples cannot validate new exit rules. No live worker changes.

## Phase 78 · Profit protection

Keep Phase 75 and 76 archives and reports locally. Run `python -m server.phase78`, then `npm run build` in web. Open [Phase 78](http://127.0.0.1:8791/?hub36#78) with the hub and Phase 35 running. Choose a window and click a rule to inspect its impact. The star marks the frozen selection. Local files under data/phase78 and web/public/study78.json are excluded from Git.

Replay Phase 74 with 10,000 simulated USDT per period, identical entry times and allocation percentages, existing stops and a seven-day limit. Test five alternatives separately. After a 3% rise, move the stop to cover costs from the next minute or sell half at the target and retain the original exit on the balance. Other rules trail the prior peak by 5% or three times the entry ATR from 14 closed hourly bars, or tighten the entry stop linearly from 5% to 1%. Stops take precedence on ambiguous bars. Gaps can defeat break-even. Fees of 0.10% and slippage of 0.05% apply per side to the quantity filled. Attribution fixes original trade budgets, while the portfolio compounds.

Select the highest 2024 net return among the five at 1.5× costs before evaluating Jan–Jul 2025. The other seven windows are diagnostic. Both main periods require ≥99% coverage, complete regimes, ≥50 trades on ≥20 dates, positive halves and stress, drawdown ≤30% and positive stressed lower bounds against cash and Phase 74 (20,000 paired circular 14-day draws at 0.05/28). Break-even returned 18.82% versus 23.00% originally in evaluation and failed both bounds. Previously reviewed samples only. No change to live workers.

## Phase 79 · Signals before large wins

With Phase 75 and 76 archives and reports present, run `python -m server.phase79` and then `npm run build` from web. Open [Phase 79](http://127.0.0.1:8791/?hub36#79) with the hub and Phase 35 running. Select a period to compare medians and inspect kept trades, missed large wins and retained losses. Protocol, model and report stay under data/phase79. The web copy in web/public/study79.json is local too.

Using Phase 74 exits, a large win means realized net strictly above 10%. All other entries, including small wins, are negatives. Only the median table excludes 0–10% outcomes. Closed inputs are the asset and BTC 24-hour changes, asset hourly volatility over 24 returns, last-hour volume relative to the preceding 24-hour median and BTC taker buy share in the last hour. Decisions precede entry by one minute. Missing inputs are skipped.

Fit one L2 logistic model (penalty 4, unpenalized intercept) on 223 trades from seven windows in 2021–2023. Freeze scaling and median training logit before scoring both later windows independently. AUC measures ranking against all other entries. Each 10,000 USDT simulation retains original slots, allocations, costs and exits. Require AUC above 0.5, improved large-win share, ≥99% coverage without missing signals, ≥50 entries on ≥20 dates, positive halves and 1.5× cost stress, drawdown ≤30% and positive stressed lower bounds versus cash and Phase 74 (20,000 paired circular 14-day samples, tail 0.05/28).

The filter retained 8 of 21 large wins in 2024 and 5 of 8 in Jan–Jul 2025. It failed both evaluations. These periods were studied previously. Associations do not establish causes or live accuracy. No live signals change.

## Phase 80 · Monthly retraining and market regimes

Keep the Phase 79 prerequisites and report. Run `python -m server.phase80`, then `npm run build` under web. Open [Phase 80](http://127.0.0.1:8791/?hub36#80) with the hub and Phase 35 running. Choose a period, then select either model for its regime and monthly tables. The protocol and report under data/phase80 and web/public/study80.json stay local.

Compare the original Phase 74 portfolio, frozen Phase 79 filter and expanding monthly refit on identical opportunities. Each UTC month starts with only labels whose full seven-day horizon ended strictly before the cutoff. Refit scaling, logistic coefficients and median threshold together. Portfolio balances reset only between evaluation periods. Both periods must pass Phase 79 gates plus a positive stressed paired lower bound against Phase 79. No live worker or schedule changes.

For diagnosis only, split by the latest completed BTC daily close relative to seven days earlier. Up starts at +3%, down at −3%, otherwise sideways. Missing history stays separate. Monthly drift averages the absolute shifts of the five feature means in original training standard deviations. Compare drift with monthly Brier error minus that of a constant prediction using the original large-win rate. The correlations across 19 months are descriptive and cannot identify a cause.

Refitting improved 2024 net from 10.05% to 15.77% but reduced Jan–Jul 2025 net from 31.77% to 26.90%. Only 49 and 13 trades passed respectively. Neither window met the gates. These historical samples were used in earlier research.

## Phase 81 · Transfer to unseen assets

Keep the Phase 24 daily database, Phase 61 BTC archive and Phase 79 report. Run `python -m server.archive81` to lock membership and verify 120 monthly Binance Spot minute files with published SHA-256 checksums. Run `python -m server.phase81`, then `npm run build` in web. Open [Phase 81](http://127.0.0.1:8791/?hub36#81) with the hub and Phase 35 running. Select a period and portfolio for asset counts and gate results. Data under data/phase81 and web/public/study81.json stay local. Missing files block the replay. No substitution or live changes.

For Jan–Apr and May–Aug 2024, independently rank Phase 24 symbols by the preceding 30 complete UTC days of mean quote turnover. Require ≥10 million USDT daily on average. Take the top 15 excluding BTC, ETH and SOL. Only these three original assets supply training outcomes, including monthly refits after a full seven-day label embargo. The two panels contain 18 distinct test assets. This is a limited historical list with possible selection bias. Dates were studied previously. The test measures transfer across symbols.

Reserve two days per window for history. Split 10,000 simulated USDT into 15 equal balances, each compounding independently at Phase 74 position weights and costs. Average normalized daily balances before measuring drawdown. These returns differ in construction from earlier shared-capital tests. Both periods must pass Phase 79 gates with daily drawdown and positive stressed lower bounds versus cash and Phase 74. Monthly refits also need a positive bound versus Phase 79. Neither filter passed. Across 310 original trades both periods lost money under all three methods.

## Phase 82 · Cost attribution

Keep the Phase 81 archives and reports. Run `python -m server.phase82` and then `npm run build` under web. Open [Phase 82](http://127.0.0.1:8791/?hub36#82) with the hub and Phase 35 running. Select a window and portfolio. Select an asset for its trades or toggle the filter for positive gross results that became nonpositive. The report and its web/public/study82.json copy remain local.

Phase 81 capital is split equally across 15 assets. Gross P&L uses the simulated quantity and reference price change. Deduct slippage of 0.05% on each side plus 0.10% fees on each adjusted fill. Separate replays scale both costs by 0, 0.5, 1 or 1.5 with identical entries, exits and reference prices. Quantities and later balances change, so the zero-cost simulation can differ from gross P&L. Zero costs are hypothetical. No trading settings change.

Across 310 original trades, five flipped. The filtered portfolios reuse some of those trades. In Jan–Apr 2024 the original portfolio gained 20.00 USDT before costs and lost 44.06 after costs. In May–Aug all three methods lost money even in the zero-cost replay.

## Phase 83 · Investment benchmarks

Keep the Phase 81 inputs and report. Run `python -m server.archive83` to check for supplemental Binance Spot daily bars with published checksums, then `python -m server.phase83`. Run `npm run build` in web. With the hub and Phase 35 running, open [Phase 83](http://127.0.0.1:8791/?hub36#83). Choose a period, one bot and one benchmark for the chart and asset breakdown. Results stay local in data/phase83 and web/public/study83.json.

Each method starts each period with 10,000 simulated USDT split equally across the same 15 assets. After two warm-up days, cash earns zero, buy-and-hold invests once, and weekly DCA splits starting cash into equal purchases every seven days without deposits. The SMA 200 rule holds while the last close exceeds the 200-day mean. Trend holds while SMA 20 exceeds SMA 50. Daily strategies use completed UTC days, execute at 00:01 UTC and liquidate at the final minute open. Missing warm-up remains in cash (97 days for FTT under SMA 200 in the first period). Bots retain Phase 81 rules. Fees are 0.10% plus 0.05% slippage per side.

Equity, maximum drawdown and average invested share use aggregate daily closes. Different exposures limit direct risk comparisons. Each bot must outperform all five controls net and show positive lower bounds for relative growth at 1.5× costs across both periods (20,000 paired circular 14-day draws, tail 0.05/30). No bot passed. The dates were studied previously. No live settings changed.

## Phase 84 · Risk and return attribution

Keep the Phase 83 archives and report. Run `python -m server.phase84` and then `npm run build` in web. Open [Phase 84](http://127.0.0.1:8791/?hub36#84) with the hub and Phase 35 running. Choose a window, a bot and a comparison strategy. The attribution table always refers to the selected bot and the equal-weight basket. Data under data/phase84 and web/public/study84.json stay local.

Keep the Phase 83 dates and equal asset balances. Limit each entry to 25% of its asset balance. Weekly DCA divides 25% of initial capital. Extra buy-and-hold controls start at 5% and 10%. Price appreciation can raise exposure above the entry cap. A common cap does not equalize volatility. Daily Sharpe uses sample standard deviation. Sortino uses the root mean square of negative returns with nonnegative days entered as zeros. Both use a zero target and √365 annualization. Undefined ratios are blank or dashed.

Market P&L uses the equal-weight basket held throughout at the bot’s time-weighted average entry notional. Timing is the difference from holding the basket only over realized trades. Selection compares chosen assets against that basket over those intervals. For intraminute stops use the next open as a common mark and book the difference to the simulated sale separately. Subtract trading costs. These are retrospective allocations, sensitive to the chosen reference and exit rules.

No bot cleared all seven net and stressed relative-growth comparisons in both windows (20,000 paired 14-day circular draws, tail 0.05/42). Short, reused windows limit inference. No changes to live workers.

## Phase 85 · Asset selection versus a synchronized basket

Keep the Phase 79 report, Phase 81 archives, Phase 24 daily database and verified BTC minute history. Run `python -m server.archive85` once for the additional public Binance Spot ZIPs, then `python -m server.phase85` offline and `npm run build` in web. Open [Phase 85](http://127.0.0.1:8791/?hub36#85) with the hub and Phase 35 running. Archives stay in data/phase81, protocol and results in data/phase85 and the local export in web/public/study85.json. Missing or incomplete panels block generation. No live orders or automatic changes.

The primary comparison uses monthly Phase 80 on prior 30-day turnover ranks 16–22 of the Phase 24 non-training pool (1M USDT daily average floor). Fixed Phase 79, Phase 74 and ranks 1–15 are diagnostic. January–April and May–August 2024 UTC each start with two warm-up days. These dates were studied before. The added symbol-window pairs test transfer within this limited universe.

Each portfolio starts with 10,000 USDT. Reserve non-overlapping seven-day slots from closed pullback-volume signals before testing outcomes. Enter at the next minute open. Phase 74 sets 12.5% or 25% of an equal initial sleeve and a seven-day hold with or without a 5% stop. A buys the pick, B divides the same budget across all peers including A, C divides it across positive trailing 24h peers or stays in cash. Each leg exits independently. D buys and holds 5% equally. E earns zero. Fractional research fills use a 5 USDT floor, without historical exchange lot filters or depth. Fee 0.10% and slippage 0.05% per side, both stressed 1.5×.

Require at least 50 entries on 20 dates, positive halves and stressed net, daily drawdown at most 30%, higher net and positive stressed relative lower bounds over B–E in both windows (20,000 paired 14-day circular block draws, tail 0.05/28). The primary A minus B differences were +92.21 and −9.42 USDT with 31 and 38 entries. Both stressed lower bounds against B were negative. Insufficient evidence for promotion.

## Phase 86 · Planner replay

With the checksum-verified Phase 61 minute archives, run `python -m server.phase86` from the root, then `npm run build` in web. Open [Planner replay](http://127.0.0.1:8791/?hub36#86) or use the Phase 35 link. Rerun both commands to update the journal snapshot. History is cached in data/phase86 and web/public/study86.json stays local. No feed changes, trading actions or promotion.

BTC, ETH and SOL use April through July UTC in 2024 and 2025 separately with 80 days of warm-up. Each five-minute decision uses closed bars and shares Phase 35 context, price levels, sizing and expiry. Use the five-minute close as anchor instead of ask. Require TP2 net reward/risk ≥1.25, eligible market and BTC context and a possible score ≥70 even allowing all missing gates their maximum. Historical spread, flow, depth, news, size and quote latency cannot be verified. This is a price-only diagnostic on reused dates.

Reserve one plan per asset. From one minute later require a minute open in the original zone and rising 5m and 15m trends. Recheck the price conditions each five minutes. Cancel on style or market invalidation or a prior stop/TP2 touch. Stop first on ambiguous bars, gap at open, trail from the next bar after TP1, exit at TP3 or timeout close. Limits are 3h capped at Thai midnight, 7d and 30d. Only closed plans enter totals. Fee 0.10% plus slippage 0.05% per side, stress both 1.5× on the same fills. Each plan references 10,000 USDT independently. Across 178 closes, 77 won, gross +529.18, net −611.27, stressed −1,181.50 USDT. These sums cannot establish portfolio returns or live accuracy.

## Phase 87 · Paired entry comparison

Keep the Phase 61 archives and Phase 86 historical report. Run `python -m server.phase87` at the root and `npm run build` in web. Open [Entry comparison](http://127.0.0.1:8791/?hub36#87) or follow the planner link. Select an asset or style, then a method to inspect each year. Files in data/phase87 and web/public/study87.json stay local. No service changes or live orders.

Use Phase 86 decision slots for all six methods. Reconcile the original counts and closed outcomes before publishing. Keep the 5m and 15m alignment, expiry, cancellation, frozen exits and costs. Compare the original zone with a 0.35–0.50 ATR dip below entry, a closed red minute then green close above its high, extra 1h and 4h alignment, breakout and retest, or net TP2 reward at least 1.5 times stop loss under 1.5× costs. Reversal, alignment and cost filters retain the original zone. Retest requires a completed 5m close above the original resistance then a minute open between resistance and 0.15 ATR above it, below TP1 with net TP2 reward/risk ≥1.25. Reduce units on higher entries to cap original spending and stop risk.

Skipped plans earn zero. Exclude unresolved slots for everyone. A skipped winner or loss refers to an original close with no alternative fill. Shared fills can also differ in price and time. Independent plans can overlap across alternative slots, so sums are diagnostic USDT, without a shared portfolio. Only the full panel is tested. Each April–July window needs 100 closes, positive stressed net and positive lower bounds over cash and original on stressed sums by UTC creation day (20,000 paired circular 30-day draws, tail 0.05/20). These short reused histories lack live quotes, depth and news. No rule passed. The cost filter closed 39 and 52 plans, net −248.80 and +548.11 USDT. ETH alone contributed +819.28 in the second window. No promotion.

## Phase 88 · Exit comparison

Keep the verified Phase 61 archives and Phase 87 records. Run `python -m server.phase88` from the root, then `npm run build` in web. Open [Exit comparison](http://127.0.0.1:8791/?hub36#88) or use the planner link. Choose a window, asset or style and an exit row. Local inputs, selection and results stay in data/phase88. The web export web/public/study88.json is ignored by Git.

Replay the same Phase 87 cost-filtered buys on BTC, ETH and SOL. Reconcile original closes and slot counts in April–July 2024 and April–July 2025. Compare the original trail with TP2, frozen resistance (TP2 if at or below entry), thirds at TP1/2/3, moving to normal-cost breakeven after TP1 with TP3 exit, trailing the peak by twice the mean true range of 14 closed 15m bars after TP1, and selling at the open after a 15m close with SMA5 at or below SMA14. Shared stop, entry size and timeout. Apply stop changes from the next minute, use the open through gaps and prioritize stops on ambiguous intrabar touches. Deduct 0.10% fee and 0.05% slippage per side, stress both by 50% on identical fills. Exclude incomplete plans across all methods.

Lock the alternative with the highest minimum stressed total across the two original windows before comparing exits in August 2024–March 2025. This extra period was outside the Phase 87 entry selection but overlaps other research. Require 100 matched closes, positive normal and stressed sums in both equal calendar halves by entry date, and positive stressed lower bounds vs cash and original (20,000 circular paired 30-day draws by UTC entry day, tail 0.05/12). The locked breakeven rule returned −1,073.76 USDT over 91 closes versus −694.40 originally. All seven totals were negative. Overlapping hypothetical plans, incomplete quote and news history, no shared portfolio, promotion or live changes.

## Phase 89 · Market filters

Keep Phase 88 inputs and the verified Phase 61 archives. Phase 73 storage must also contain July–December 2023 minutes for BTC, ETH and SOL. Run `python -m server.phase89` from the root and `npm run build` in web. Open [Market filters](http://127.0.0.1:8791/?hub36#89) or follow the link from the planner. Select a development window, asset and factor. The earlier check shows only the locked rule and controls. Local files in data/phase89 and web/public/study89.json are excluded from Git.

Retain Phase 87 cost entries, original exits and fixed slots. Use closed bars at plan creation for planner state, SMA5 vs SMA14 on 15m/1h/4h/1d, standard deviation of 24 hourly returns (1%), relative 24h performance vs BTC, hourly volume vs 1.5 times the preceding 24-hour median, support within one ATR and room to resistance of at least one ATR. Previously blocked conditions cannot be evaluated. Only closed observations count. Skipped trades contribute zero.

Select one of 22 single conditions by maximizing the smallest improvement in stressed USDT over the three Phase 88 windows. Retain ≥10 and skip ≥1 close per window. Lock before checking October 2023–March 2024 with 80 days of warm-up. This is an earlier replication on archives used elsewhere. Require ≥100 closes, positive results in each half under both costs and positive stressed lower bounds vs cash and unfiltered using 20,000 paired circular 30-day draws by UTC entry date at 0.05/44. Plans may overlap without shared capital. No live changes.

ETH/SOL outperforming BTC returned +472.92 USDT over 87 closes versus +392.66 unfiltered. Excluding BTC alone returned +499.93 (additional diagnostic). The second half lost 169.18 and both lower bounds were negative. No promotion.

## Phase 90 · Plan quality models

Keep the Phase 88 inputs, Phase 89 report and their verified minute archives. In the project virtual environment install the existing optional dependencies with `python -m pip install -r requirements-ml.txt` if needed. Run `python -m server.phase90` at the root, then `npm run build` in web. Open [Plan quality](http://127.0.0.1:8791/?hub36#90) or use the planner link. Select a period and model, expand the calibration details or browse historical plans by symbol. Audit checks always cover all three periods. Local cache data/phase90 and web/public/study90.json stay outside Git.

Reconstruct the October 2023–March 2024 initial set. Evaluate April–July 2024, August 2024–March 2025 and April–July 2025 sequentially. Expand training only with earlier plans whose entire possible holding horizon ended before each boundary. Use 13 creation-time variables, training-only scaling for regularized logistic regression and 40 shallow gradient boosting trees. Fit net win and stop exit separately. Stops include profitable trails. Estimate conditional gain and loss from training averages per unit of planned risk, scaled to each plan. Keep positive expected net value only. Original net shows what a skipped plan would have earned or lost. This estimates outcomes conditional on Phase 87 cost-filtered simulated entries with the original exits. Unfilled plans are outside the study.

Require 100 retained entries total, at least 20 per fold, positive normal and stressed net in each, both Brier scores below training-rate controls, five-bin calibration errors ≤5%, and positive stressed lower bounds over cash, all entries, excluding BTC and Phase 89. Use 20,000 paired 30-day circular draws within windows, tail 0.05/8. Previously studied periods informed the Phase 87 and 89 rules. Overlapping observations do not form a shared portfolio. Quotes, depth and news are incomplete. Neither model passed. Historical estimates remain isolated from live plans.

## Phase 91 · Interrupted plan recovery

Open [Plan recovery](http://127.0.0.1:8791/?hub36#91) or follow the link from Phase 35. Build with `npm run build` in web. The Phase 35 backend starts the recovery worker on startup and checks every five minutes with the browser closed. Windows users with Phase 35 sign-in enabled need no additional startup entry. Inspect with `.\phase35-startup.ps1 Status`. The page polls every minute and flags reports older than 12 minutes. No work occurs while the computer is off.

The read-only report at /api/recovery91 separates uninterrupted forward observations, interrupted simulated entries, unconfirmed interruptions and hypothetical HOLD scenarios. Only original CLOSED results contribute to the forward win rate. Expand any plan to inspect frozen levels, cause and timing. HOLD defaults to non-overlapping hypothetical entries per symbol. Positive and negative sums describe potential missed gains and avoided losses without a shared portfolio.

Use the recorded simulated entry including its original slippage, most recent saved stop and reached targets. Replay from the first complete minute after the last recorded quote proof. For a pending exit use the next eligible full-minute open. Otherwise simulate TP3, stop or time exit with stop priority on ambiguous candles and next-bar trailing after TP1. Price gaps fill at open. Skip the partial first minute. An unconfirmed or HOLD scenario uses a later minute open inside the original zone without claiming live confirmation. Fees are 0.10% and slippage 0.05% per side. Intraminute timing, spread and depth cannot be reconstructed. Missing candles block replay. Never backdate orders or overwrite the Phase 35 journal.

Use local closed bars first. Missing intervals use bounded Binance public Spot history with cooldowns, at most one page of up to 1,000 candles per asset per cycle. Data stays under data/phase91. For a manual snapshot run `python -m server.phase91` offline or append `--recover` to request missing minutes. This also exports web/public/study91.json for the next build. When upgrading an already running legacy Phase 35, `python -m server.phase91 --bridge` updates the local dist snapshot until the old server stops or the new endpoint takes over. No bridge is required after a normal start.

## Phase 92 — Daily plans

Open [Daily plans](http://127.0.0.1:8791/?hub36#92) or the [standalone view](http://127.0.0.1:8798/?phase92) with Phase 35 running. Auto prioritizes tracked positions, unblocked queued plans, unblocked previews, then blocked scans. The latest rule score breaks ties. Pin a symbol to keep it selected. Times use the browser clock zone.

A preview is hypothetical until the observer registers and confirms it. Entry size assumes the top of the zone. Tracked plans use the simulated fill and current trailing stop. Each exit estimate uses the whole size with Phase 35 fees and slippage. Paused or stale data hides the levels. This read-only view sends no orders and changes no experiments.

Only completed forward observations matching asset, timeframe and regime with finite net results count. The 30-close display threshold is a reporting choice. Historical win rate does not predict a new plan. Run `node --experimental-strip-types --test technical.test.mjs daily92.test.mjs` in web with Node 22.14.

## Phase 93 — Entry and exit comparison

Open [the comparison](http://127.0.0.1:8791/?hub36#93) from Daily plans. Phase 35 refreshes the read-only report every 30 minutes after its next normal start. For an older running server, run `python -m server.phase93` from the project root with the environment active. This writes a local snapshot to data/phase93 and existing web/public and web/dist folders. Check the report timestamp. No external requests or new subscriptions.

The original WAIT_CONFIRM and HOLD plans are separate. Replay uses recorded scores, regimes and levels with closed one-minute candles, bypassing live confirmation. The next open must lie strictly between stop and TP1. Zone entry waits for an open in the original zone before expiry or invalidation. Entry size can only shrink to preserve original estimated risk and capital limits. Compare full exits at TP1, TP2, TP3 or TP3 with a trailing stop effective the minute after TP1. Stop takes priority on ambiguous bars. The same time limits apply throughout.

Missing or unfinished paths exclude a plan from every method. No fill contributes zero to total P&L. Mean return and PF use closed trades only. Fees of 0.1% and slippage of 0.05% per side double in the stress column at unchanged size. Historical spread, executable depth and latency are unavailable. Overlapping plans are dependent and totals cannot represent portfolio returns. The 30-close win-rate display minimum provides no statistical approval. This exploration leaves forward studies, thresholds and execution untouched.

## Phase 94 — Strategy archive

Open [Strategy archive](http://127.0.0.1:8791/?hub36#94) or [the standalone page](http://127.0.0.1:8798/?phase94). Select a phase and group or search by strategy ID. Select a row to inspect its windows, sample counts, drawdowns and stressed results where recorded. The cards open specific comparisons, including the separate Phase 89 check of the locked rule against its baseline.

Run `python -m server.phase94` from the project root to refresh the snapshot after updating older reports. The command reads existing summaries under data/phase* and web/public, then writes data/phase94/report.json and study94.json in existing web/public and web/dist directories. It performs no downloads, retraining, new holdout runs or trading. A fresh checkout needs local reports. The coverage panel lists exclusions and unavailable files.

Rank by the highest minimum net result within each comparable table. Omit train and dev columns when other windows exist. Incomplete rows remain unranked. The stressed minimum is separate and may come from a different window. Positive counts describe windows, not winning trades. Single samples, overlapping dates, controls, repeated methods and differences in costs prevent interpreting these rankings as independent confirmation. No strategy is promoted.

## Phase 95 — Strategy comparison

Open [Strategy comparison](http://127.0.0.1:8791/?hub36#95) or [the standalone page](http://127.0.0.1:8798/?phase95). Select a strategy for window details. The cost switch changes the comparison columns only. Rankings use the highest worst return at double costs, then the highest worst normal return. Strategies with no buys in a window are unranked. Cash, BTC hold and an equal initial BTC/ETH/SOL basket are separate controls.

Run `python -m server.phase95` from the project root. It requires existing Phase 24 BTC daily warm-up, verified Phase 61 Binance Spot minute archives and Phase 88 entry files. The script checks the Phase 17 cutoff, locks its protocol under data/phase95, writes report.json and exports study95.json into existing web/public and web/dist folders. It never downloads data or touches forward experiments. If inputs fail validation, the run stops and the last successful snapshot retains its original timestamp.

Each independent UTC window starts with 10,000 USDT and ends flat. Windows cover Apr–Jul 2024, Aug 2024–Mar 2025 and Apr–Jul 2025. Per side, model 0.10% fees and 0.05% slippage, then double both. Keep original exposure rules, so risk and time invested differ. Drawdown uses day-end marks including final liquidation. A buy counts a new fill or an allocation increase.

Phase 29 uses Monday confirmation. Phases 67 and 68 rebalance at the first open and every 14 days. Five swing variants reuse the seven-day Phase 73 slots, including both Phase 75 filters. Phase 89 rechecks the cost and relative-strength filters on archived candidates, reconstructs stop/target/timeout exits and enforces cash availability with fixed planned units. This proxy lacks historical live news, depth and execution latency. The periods were previously researched. These exploratory results neither establish future performance nor authorize a change to the daily planner.

## Phase 96 — Market regime routing

Open [Regime routing](http://127.0.0.1:8791/?hub36#96) or [the standalone page](http://127.0.0.1:8798/?phase96). Select a window to see net contributions grouped by entry regime. Switch between normal and doubled fees and slippage. Run `python -m server.phase96` in the project environment after Phase 95. It requires the Phase 95 report and its local archives. It locks data/phase96/protocol.json, reconciles standalone Phase 73, 75 and 89 results against Phase 95 and writes report.json and local study96.json snapshots. A failed run leaves the previous successful snapshot in place. No new feed, orders or forward-study writes.

Use the latest 24 closed UTC hourly BTC returns with a one-minute execution delay. Sample standard deviation of at least 1% overrides direction and blocks new entries. Otherwise a 24h change of at least 3% selects Phase 73 with a 5% stop, 1% to below 3% selects Phase 75 full, and strictly between −1% and 1% selects the Phase 89 relative-strength proxy. At or below −1% skip entries. Only existing signals of the chosen rule may enter. Original exits and sizes stay fixed by rule. Each window starts with 10,000 USDT shared across symbols. Overlapping positions in the same asset are skipped.

The benchmark is Phase 75 full. Compare daily closing drawdowns and net returns within each reset window. The 95% interval uses 5,000 paired circular 14-day block resamples of the daily log return difference, keeping each period separate. Historical selection and repeated data use limit inference. No automatic promotion.

## Phase 97 — Earlier market tests

Open [Earlier market tests](http://127.0.0.1:8791/?hub36#97) or [the standalone view](http://127.0.0.1:8798/?phase97). Compare Phase 75 full, the unchanged Phase 96 router and BTC hold. Select a quarter for buys, costs, balances and daily P&L by market. The toggle doubles both fees and slippage.

Run `python -m server.archive97` then `python -m server.phase97` from the project environment. These offline commands require the existing Phase 73 and 61 verified minute archives. They lock the protocol and cache candidates in data/phase97, write report.json and export study97.json into existing web/public and web/dist folders. Incomplete or mismatched inputs stop the run. Check the timestamp for a previous successful snapshot.

Each UTC quarter begins with 10,000 USDT and ends flat. Use Q2–Q4 2022, Q4 2023 and Q1 2024. Other quarters since January 2021 before April 2024 lacked uninterrupted BTC, ETH and SOL minutes including 80 warm-up days. The periods do not overlap Phase 95 evaluation windows, but earlier research used these dates. Protected data and live ledgers remain untouched. These are exploratory results. Quarter start dates and trade slots can differ from older studies. Phase 89 candidates use historical candles without live news, order book or latency confirmation.

The 30-day BTC return through yesterday classifies each day for attribution only. At least +10% is bull, at most −10% is bear, otherwise sideways. Sum daily equity changes including overnight positions and costs. Do not compound across resets. Phase 96 retains its 24-hour rules. The interval uses 5,000 paired 14-day circular block resamples within quarters for the mean daily log return difference in basis points.

## Phase 98 — Four forward paper portfolios

Open [the standalone competition](http://127.0.0.1:8799/) or [its hub page](http://127.0.0.1:8791/?hub36#98). Start with `.\start.ps1 -Phase98` on Windows or `sh start.sh --phase98` on macOS/Linux. With dependencies and the frontend already built, use `python -m server.phase98`. Run one instance. Windows users can run `.\phase98-startup.ps1 Install` after setup for a silent launch at sign-in. Use Status to verify or Uninstall to remove only this shortcut. Closing a browser leaves the backend running. A manual terminal launch depends on that terminal staying open.

The public Binance Spot worker and SQLite journal are isolated under data/phase98. No account, keys or orders to a broker. All four books start together with 10,000 simulated USDT each once verified BTC, ETH and SOL quotes can fill the passive benchmarks. C buys BTC and D splits its initial budget equally with no rebalancing. A waits for the Phase 75 full filter. B uses Phase 96 routing. BTC 24h volatility takes priority, then strong markets use Phase 73, up markets Phase 75 and ranges the Phase 89 proxy. No new positions in down or volatile regimes. Existing positions keep their exits.

Swing checks run in the first 30 seconds one minute after each UTC hour, using closed candles. Each qualifying pullback reserves a seven-day opportunity per asset even when filtered out. The relative-strength proxy checks five-minute setups with minute confirmation while watching a zone. It uses the historical research rules without assuming a live news or flow confirmation. Real bid/ask, available size, latency, missed slots, and quote-driven stops or trailing exits can cause differences from candle replays. No retrospective fills. No guarantee of returns.

A fill requires a later eligible book update at least 250 ms after intent with enough displayed size. Pay 0.10% fee and 0.05% adverse slippage per side in addition to spread. Unfilled active buys expire after five seconds. Valuation uses fresh bids before exit costs. Gaps can cause missed stops and delayed exits. Pause freezes the four local books including exits, cancels pending buys and retains holdings. Resume uses eligible live prices only. Loss of power, sleep or network prevents trading. Restart restores the ledger, drops unfilled buys and keeps outstanding exits. Expand journal reasons to inspect fill evidence. Use `python -m pytest -q tests/test_phase98.py` offline.

## Phase 102 — 20 Binance Spot markets

Open [Live Desk](http://127.0.0.1:8778/?lang=en) → Trading plans → Phase 102. This replaces the six-coin comparison in the UI. ADA, DOGE, AVAX, LINK, DOT, BCH, NEAR, ATOM, UNI, ETC, FIL, TRX, XLM and AAVE join the original six against USDT. The feed count covers 17 research-only markets. BTC, ETH and SOL use the original feed. Phase 15 starts the new groups six seconds apart. Missing fresh data disables the affected quotes. Restarting interrupts open observations.

With the Phase 101 archives present, run `python -m server.archive102` then `python -m server.phase102`. Local files are reusable. The comparison adjusts for 80 tests on Jan 2022 through Jul 2025, with current tick sizes fixed for replay. The universe was chosen from currently listed coins and overlaps prior research. Results are exploratory. The BNB daily breakout panel splits on April 1, 2024 UTC, excluding trades crossing that boundary. Each contribution is a group's net return sum divided by all trades in its period. The 95% interval for the difference resamples occupied weekly entry blocks independently within periods 50,000 times. This is descriptive, with no guarantee of future performance.

## Phase 103 — Daily breakout review

Open [Live Desk](http://127.0.0.1:8778/?lang=en) → Trading plans → 103. Select 1d for the BREAKOUT card. Research only. The filter pauses on missing data, falling or volatile BTC, daily volume below the preceding 20-day average, taker buy share ≤50%, or a close below the top quarter of the daily range. These closed-bar checks are hypotheses about failed breakouts. No orders are submitted.

The last 20 baseline trades per symbol closed by UTC midnight must average positive net. Paused scenarios remain under observation so this rolling gate can recover. Forward evidence starts independently with newly stamped plans, excluding late and interrupted paths. The service needs complete data in the first minute of the UTC day (07:00 Bangkok) and continuity through exit. Starting at noon allows inspection but excludes that day's late daily plans. Accumulating 20 closes can take months.

Run `python -m server.phase103` with the Phase 102 archives. The exploratory replay reuses Jan 2022 through Jul 2025. Both groups exclude warm-up trades and share baseline execution costs, entries, exits and non-overlap constraints. No replacement trade is taken while a skipped baseline trade is active. Forward evidence stays separate.

## Phase 104 — Entry, exit and filter diagnostics

Open Live Desk → Trading plans → 104. Switch between pooled trades and the selected coin. Run `python -m server.phase104` with the Phase 102 archives. This exploratory replay reuses January 2022 through July 2025 after the same rolling warm-up as Phase 103. Compare each filter alone and remove one from the full set. The profile shows how often a condition holds within winners and non-winners, not a probability of winning.

Paired exits use identical baseline fills with 72 hours of complete follow-up, stop first, fixed 1R/2R without trailing or the original trail capped at 24 hours. Retests require a later bullish five-minute candle to touch the level and close back above it before UTC midnight without hitting the original stop. Enter at the next minute open within the original distance limit. Compare against the matched original entries and check how many opportunities were missed. Alternate paths may overlap. Results include modeled costs and do not establish a profitable strategy.

Phase 15 also runs an isolated daily breakout observer in `data/phase104/noon.sqlite3`. It starts once per symbol on fresh eligible data between 12:00 and 12:59 Bangkok. It uses the 07:00 levels, two complete five-minute candles after activation and the original exits. Pending plans expire at 07:00 the next day. No catch-up, replacement orders or real trading. Shutdown interrupts open observations. This independent baseline has no Phase 103 filter.

## Phase 105 — Three 2R research variants

Live Desk → Trading plans → 105 compares immediate breakout confirmation, a subsequent five-minute retest and reclaim, and the same retest subset when BTC is in range, rising or rising strongly. All use a stop one original risk unit below the planned level, a fixed target two units above it and a 72-hour limit. Fill differences affect realized reward and risk. No automatic promotion or orders.

Run `python -m server.phase105` on the Phase 102 archives. The Phase 104 opportunity set excludes warm-up and incomplete follow-up. Scored entries run from 2023 through July 2025. Each skipped entry contributes zero to the per-opportunity mean. Trade means exclude skips. Year and BTC regime breakdowns are descriptive. Individual paths may overlap. Returns are per trade, not account returns. Cost stress scales spread, fees and slippage together.

For pooled results we resample 50,000 sets of occupied seven-day UTC blocks, keeping assets together within blocks. The 95% intervals describe three means and two paired changes versus immediate entry. Adjusted lower bounds use the 0.025/5 quantile for these five tests. Fewer than 30 observations or eight blocks yields no interval. Coin views are exploratory and the adjustment does not cover prior searches, subgroup selection or repeated use of this archive.

Phase 15 collects separate prospective observations in `data/phase105/forward.sqlite3`. The morning window starts at 07:00 Bangkok during the first minute, the noon window on fresh data between 12:00 and 12:59. Both use levels at 07:00, new closed bars after activation and later eligible live quotes. Unentered plans expire the following 07:00. Each variant skips overlaps within its session. The BTC subset shares the retest path. Do not add the rows. Live timing and spread differ from replay. Restart gaps are excluded from completed scores.

## Phase 106 — Retest chart and concentration risk

Under the Live Desk chart, select **Plot on chart** in 106. The fixed daily preview uses 60 consecutive closed UTC days and a fresh Binance quote. It shows the breakout reference, initial stop and 2R target. The illustrative quantity follows desk risk, exposure, lot and cash limits, and is hidden when the BTC gate or feed is unavailable or blocked. Session labels reflect the latest matching daily observation, refreshed about every 15 seconds. Preview levels are not confirmation or fills. No orders or changes to Phase 105 rules.

Run `python -m server.phase106` with the Phase 105 report and archives. The audit checks each coin against the original scores. Open **Historical risk and sources of returns** for January–July comparisons, BTC regime and coin contributions (group net sum divided by total trades in the period), sensitivity to removing top wins, and strict consecutive net losses ordered by close time then symbol and entry time. Simultaneous correlated paths and uneven warm-up affect interpretation. These are trade averages, not a portfolio drawdown or an independent validation.

## Phase 107 — Portfolio risk replay

Live Desk → Trading plans → 107 compares the frozen Phase 105 Retest + BTC cohort. From the repository root with Phase 105 archives and report present, run `python -m server.paths107` then `python -m server.phase107`, followed by `npm run build` in web. The private minute paths stay in data/phase107. Only the aggregate report is served locally. No worker restart or orders are required.

Each scenario starts with 10,000 USDT. Entry size uses current liquidation equity, 0.25%, 0.5% or 1% planned loss at the ATR-based stop including costs, a 25% allocation cap, available cash and a 10 USDT minimum. Fractional quantities ignore historical lot increments. Same-symbol overlaps are skipped. Exits precede simultaneous entries, which use alphabetical symbol order. Guarded runs additionally reserve up to 3% total planned risk and 1.5% for each group linked to a position by Pearson correlation ≥0.70 over 60 prior closed daily returns. Missing correlations are treated as linked. Limits apply when adding positions. Gaps and subsequent moves can exceed them.

Returns include entry and exit costs. Double costs rerun sizing and eligibility. Drawdown uses minute-close liquidation marks and modeled exits, so intraminute extremes are omitted. The loss slider compounds full per-trade losses without gaps or simultaneous trades. This is a historical sensitivity test on previously studied data, separate from Phase 105 forward observations.

## Phase 108 — Offline robustness study

Open the [standalone backtest](http://127.0.0.1:8778/?study=108&lang=en) or Live Desk → Trading plans → 108. This adds only a local historical report. It neither starts a trading worker nor changes the live universe. To reproduce after Phase 102, run these steps from the project environment.

1. `python -m server.archive108` downloads missing public Binance Spot monthly 1-minute archives and SHA-256 checksums. It checks listing dates, skips missing months, respects provider cooldowns and reuses Phase 102 inputs. Allow several GB for local files. Production quotes never come from archives.
2. `python -m server.paths108` builds the development sample. It needs 60 continuous closed UTC days for levels, uninterrupted forward coverage and 20 completed baseline paths to warm up each coin. Missing periods are not interpolated. Archive coverage starts in January 2018 where available. Scored trades begin later. Current tick sizes are frozen. Choosing currently listed pairs introduces survivorship bias.
3. `python -m server.phase108` ranks the three fixed 2R variants, locks one choice, evaluates a separate cohort once and publishes an aggregate report. Reruns reuse saved results. Keep the local protocol, selection and final files intact. Optionally run `python -m server.bridge108` with Phase 107 paths to attach the original-versus-expanded comparison. Run `npm run build` in web. The generated report and archives stay outside Git.

The fixed Phase 107 guarded portfolio starts with 10,000 USDT at 1% planned loss per trade, 3% total and 1.5% per linked group. Trading costs scale by 1, 1.5, 2 and 3. Returns and minute-close drawdowns refer to separate portfolios. BTC regime portfolios select by the 24-hour BTC context at setup, with a separate high-volatility bucket. They cannot be added together. The ranking uses cumulative return minus maximum drawdown minus 0.1 times the fraction of negative calendar years, from first activity including partial years. At least 30 filled entries are required for ranking.

Each 2022–2025 walk-forward fold selects on expanding earlier history for 40 coins, then tests the next year through July 2025 at latest. Each interval excludes entries in its last 72 hours. Start each fold flat, stay in cash if no method qualifies, and link percentage returns. Monte Carlo draws 10,000 equal-length paths using contiguous seven-day blocks of those daily portfolio returns, including cash days. Its drawdowns use daily closes. This is sequence sensitivity, not independent evidence or generated price data.

A separate selection uses only the development assets through July 2024. The final group (GRT, CRV, ZEC, KSM, QNT, ICP, FET, ENS, FLOW, CHZ) is excluded from selection and assessed from August 2024 through July 2025 with earlier data for warm-up. BTC context and market dates overlap other research. The full-period development ranking is descriptive. Neither the cross-asset holdout nor the reused backtest demonstrates future profitability.

## Phase 109 — Historical coin selection

Open the [standalone study](http://127.0.0.1:8778/?study=109&lang=en) or follow the link on Phase 108. The page reads one local report and does not start a market feed. From the project environment with the Phase 108 development paths and archives present, run `python -m server.archive109` to obtain missing Binance public archive files for the sensitivity cohort. Then run `python -m server.inputs109`, `python -m server.phase109` and `npm run build` in web. Keep the archives and generated report local.

At 00:00 UTC (07:00 Bangkok), rank the 40 development pairs using only completed days. Require 60 consecutive days, at least one million USDT median daily turnover over 20 days and 1–8% daily return volatility over 20 days. Score turnover percentile (25%), low Amihud impact percentile (20%), 30-day return minus BTC return clipped at ±20 percentage points (25%), positive 4-hour/day/week changes (20%) and volatility near 3% (10%). Amihud uses mean absolute daily return divided by daily quote turnover, a proxy for liquidity. Ties use symbol order. The ranking is computed before checking setups. A rank is not a buy signal.

Compare top 3/5/10/20 against all eligible Phase 108 Retest + BTC paths from January 2022 through July 2025. Use the same 10,000 USDT, 1% risk, 3% total and 1.5% linked caps. The annual walk-forward selects among these sizes using prior results with at least 30 fills, breaks score ties in favour of the larger group, and otherwise stays in cash. Each year starts flat with a 72-hour entry purge at the end. Daily drawdown uses compounded daily closes. Static scenarios use minute marks. The 10 Phase 108 final assets remain excluded.

The sensitivity run adds historical XMR, WAVES, MATIC, EOS and SRM pairs using fixed modeling ticks and available archives. Incomplete days and paths are omitted. Ticker migrations are not stitched together. This limited check cannot reconstruct every historical listing, terminal loss or delisting event. All results are exploratory.

## Phase 110 · Top 5 minus Top 3

With Phase 109's local inputs and report in place, run `python -m server.phase110` from the repository root, then `npm run build` in `web`. Open [the historical ledger](http://127.0.0.1:8778/?study=110&lang=en). No provider connection or orders are involved. The generated report stays local.

The replay checks counts and net P&L against both fixed portfolios in the 40-coin development group. Match by symbol and entry minute. Filter to ranks 4–5 or select a row to inspect fills. Gross gap minus incremental simulated spread, slippage and fees equals net gap in USDT. Shared position sizes reflect cash, equity and risk limits. The BTC regime is recorded at the original breakout. Years use UTC entry dates. Exit prices precede costs.

The 95% percentile intervals compare compounded portfolio returns across 2,000 paired resamples of contiguous 7- or 30-day blocks. They describe uncertainty on previously examined data without correcting for strategy selection. Breakdown rows overlap across views and cannot establish future profitability.

## Phase 111 · Historical entry filter

With Phase 109 development inputs, local Phase 108 minute archives and requirements-ml.txt installed, run `python -m server.inputs111`, then `python -m server.phase111` at the repository root and `npm run build` in web. Open [entry quality](http://127.0.0.1:8778/?study=111&lang=en). No live feeds, holdout coins, orders or model promotion.

The pooled regularized logistic model (C=0.1) scores positive net Retest + BTC outcomes. Inputs are the prior completed 5-minute body and upper wick fractions, volume relative to the prior 24h, distances to that day's rolling high and low, seven-day return, 20-day volatility and one-day BTC return using completed UTC days. Missing windows are excluded. Annual training expands from 2022. Fit scaling on training only and accept scores at least five percentage points above training prevalence. This is a research cutoff, not a calibrated forecast.

Each 2023–July 2025 fold starts flat and purges 72h of entries at the right boundary. Compound annual portfolio returns and measure drawdown at daily closes. Compare filtered and baseline on identical windows with the original cash and risk limits. Signal medians include unfilled setups. Intervals use 2,000 paired seven-day resamples. Prior exploration and strategy selection limit interpretation.

## Phase 112 · Frozen cross-asset check

Use the local Phase 108 archives and paths for all 50 assets, Phase 109 development data and the completed Phase 111 study. In the project environment run `python -m server.freeze112`, `python -m server.inputs112`, then `python -m server.phase112`. Run `npm run build` in web and open [the report](http://127.0.0.1:8778/?study=112&lang=en). The annual scalers, coefficients, thresholds and evaluation rules are saved before loading test assets. Repeated report runs reuse the local result. No provider calls, orders or automatic promotion.

The 10 coins were excluded from training but previously examined in Phase 108. August 2024–July 2025 uses the annual Phase 111 filter trained on the 40 development coins through the previous year. A separate development replay checks agreement with Phase 111. Compare within each cohort because the periods differ. Compound annual returns after flat resets and a 72h entry purge. Recalculate sizing at 1×, 1.5×, 2× and 3× modeled costs.

Exploratory checks require at least 50 filtered fills, positive return at double costs, a positive lower 95% bound on the paired return gap (2,000 seven-day block resamples), and no single coin or exit month above half the sum of positive group profits at standard costs. Losing runs follow exit time with symbol as tie-breaker. Longest and most costly runs can differ. Attribution uses scaled realized P&L by UTC closing minute. A small winning sample cannot establish accuracy.

## Phase 113 · 100 additional historical pairs

Requires the Phase 108 local BTC minute archives, the Phase 109 daily BTC file, the completed Phase 112 frozen models and report, and the same Python environment. Run from the project root.

```sh
python -m server.archive113
python -m server.inputs113
python -m server.phase113
cd web
npm run build
```

Only the first command contacts Binance's public Spot archive. No account or payment is required. Allow several GB of local space. It verifies SHA-256 checksums, records missing months, resumes existing files and stops for provider restrictions or cooldown. The optional `python -m server.inputs113 --wait` can process complete pairs while the archive command runs. The final step requires every pair to be accounted for. Open [the local report](http://127.0.0.1:8778/?study=113&lang=en). Artifacts stay outside Git. Reopening uses the saved report.

The 100 fixed USDT pairs in `server/archive113.py` exclude all 50 Phase 108 assets. Price precision is a fixed research assumption (the final digit in each list item), not a historical reconstruction of exchange rules. The list is manually selected, not a complete point-in-time universe. Listing changes, missing days, delistings and terminal losses can bias results. Only complete UTC days and contiguous paths qualify. January 2022 starts the history for warm-up, including the 20 prior breakout requirement. The study covers January 2023 through July 2025. It retains Phase 112's annual models, 72-hour purge, BTC regime, Retest entry, risk limits, four cost levels and five checks. No new model is fitted or deployed.

**Frequency & signals** separates all candidates from model selections and capital-constrained fills. Signal outcomes can overlap and cannot be added as portfolio returns. Idle time counts days with no exits, including both ends of the sample. **Coin coverage** lists full days, missing archives, signals, fills and net contributions. Paired seven-day blocks give descriptive 95% intervals versus the unfiltered strategy and zero-return cash. Only the former enters the five checks. The study uses previously explored calendar periods and does not prove future profitability.
