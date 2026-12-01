# Master specification rollout

| Phase | Scope |
| --- | --- |
| 0 | Repository audit and approval |
| 1 | Timestamped public crypto quotes and candle recovery |
| 2 | Streaming dashboard |
| 3 | Persistent manual paper orders and ledger |
| 4 | Swing technical baseline and decision audit |
| 5 | Automated bot and independent risk controls |
| 6 | Walk-forward backtesting |
| 7 | Versioned local ML |
| 8 | Retraining and shadow evaluation |
| 9 | Eligible stocks and gold ETF feeds |
| 10 | Reliability, measurement and documentation |

## Phase 1 verification

- Offline: `python -m pytest -q` passed 16 tests with the opt-in live smoke skipped.
- Live: `PAPER_LIVE_SMOKE=1 python -m pytest tests/live/test_binance.py -q` received timestamped BTC/USDT and ETH/USDT bid/ask and recovered stored candles in all four intervals. No orders were sent during the smoke test.
- The production order endpoint returns a conflict during the ledger upgrade. Existing cash, positions and fills stay in the database and quotes can still mark positions.

## Phase 2 verification

- `python -m pytest -q` passed 17 tests with one optional live smoke skipped. `npm run build` and the strict frontend audit passed.
- Verified live bid/ask and timestamps in the browser on an isolated loopback server. The timestamp advanced in the same tab and the UI labels switched between Thai and English.

## Phase 3 verification

- `python -m pytest -q` passed 20 tests with one live smoke skipped. The frontend build passed.
- `PAPER_LIVE_SMOKE=1 python -m pytest tests/live/test_binance.py -q` completed a paper BUY and SELL from fresh bid/ask in an isolated ledger.
- The paper ledger stores eight decimal places as integers. It copies the legacy ledger once, creates a sibling backup for an existing database, and cancels pending orders on restart. Limit execution requires a crossed limit and consumes at most 10% of displayed size per quote. Slippage is applied to bid/ask without adding a second spread.

## Phase 4 verification

- The technical baseline evaluates completed 1h, 4h and 1d candles, adds EMA 20/50/200 and volume features, and persists decisions by venue, timeframe, strategy and version. The dashboard shows the hourly baseline; 4h and daily decisions are available from the signals API.
- The deterministic suite checks prefix invariance, gap and stale-data HOLD behavior, and signal deduplication. The swing baseline does not submit orders in this milestone.

## Phase 5 verification

- Every launch starts paused. Explicit Start permits entries after fresh quotes arrive. The automation switch defaults to off, and automatic orders are driven only by a confirmed live hourly close.
- Pause releases pending buys and continues protective exits. Stop also stops generating protective orders. Emergency Stop blocks all fills and cancels pending entries. Releasing it returns the bot to Pause.
- Risk uses the last verified equity across the day boundary and observes current realized plus bid-marked unrealized P&L. UTC defines the USDT day and New York time defines the USD day. Missing marks block new exposure. Tests cover daily loss, stop-distance sizing, kill, restart, protective exits, and concurrent duplicate requests.

## Phase 6 verification

- `python -m pytest -v` passed 30 offline tests with one opt-in live feed test skipped. `npm run build` and the strict frontend audit passed.
- The browser ran the research workflow on 500 actual Binance BTCUSDT hourly candles. All three baselines produced three validation-fold reports and a separate final holdout. The isolated ledger recorded zero paper fills.
- Verified the insufficient-history message, Thai and English labels, the fill disclosure, and equity/drawdown charts. At a 390 px browser viewport the report tables scroll within their panels.
- The final holdout is excluded from all validation folds. Tests verify that replacing all holdout prices leaves the fold results unchanged and check modeled latency, the stop-first rule, fees, and research input isolation.

## Phase 7 verification

- Optional scikit-learn training fits logistic regression and calibration on temporally separate samples. Label lookahead is purged at calibration and evaluation boundaries. The portable artifact stores numeric parameters as JSON.
- A CPU run on 500 real BTCUSDT hourly Binance candles produced 99 labeled final-holdout samples and the same artifact ID on a repeat run. The first run, including imports, took 17.233 seconds and the warm run took 0.617 seconds on this host.
- The offline suite passed 32 tests with one live smoke skipped. The production build and strict frontend audit passed.

## Phase 8 verification

- Shadow evaluations compare the exact same unseen closed-candle window with separate simulated portfolios and an auditable set of fixed criteria. Model changes require explicit version confirmation and support rollback.
- Tests cover holdout isolation from shadow evaluation, threshold checks, rejected and successful activation, one-time use of promotion evidence, rollback, and hybrid entry HOLD when no model is available.

## Phase 9 verification

- The optional Alpaca IEX data-only OAuth adapter covers AAPL, SPY, GLD and IAU. Tests cover scope restrictions, stale and duplicate quotes, early closes, holidays, market halt and resume, and separate candle storage.
- Live authorization and entitlement remain unverified because this workspace has no data-only OAuth token. IEX is unavailable by default. No delayed or paid fallback is used.

## Phase 10 verification

- `python -m pytest -q` passed 40 offline tests with two opt-in provider smokes skipped. Tests cover local API origin restrictions, a second process lock attempt, order expiry without a quote, and stored equity sampling. The production build and strict frontend audit passed.
- `PAPER_LIVE_SMOKE=1 python -m pytest tests/live -q -rs` passed the Binance production smoke. It received timestamped bid/ask and used it in an isolated simulated BUY and SELL. The separate IEX opt-in probe skipped because the environment has no authorized data-only token.
- A fresh Python 3.12 virtual environment installed the 34 locked dependencies for runtime, tests and optional training. Dependency compatibility and imports passed. Windows PowerShell and POSIX shell script syntax passed on the Windows host. Native macOS and Linux execution was not tested.
- In the browser, Binance quotes updated, the Gold ETF filter returned only GLD for that search, and the Thai portfolio and model reports rendered. The model trained from stored provider candles. The shadow comparison rejected the newly trained model because it had fewer than 60 unseen candles.
- With Binance connected and the browser closed, the isolated backend used 106.49 MiB working set and averaged 3.55% of one logical core over 10.03 seconds on this Windows host. This sample describes the paused bot with market workers running. It excludes model training and browser memory.

## Pooled ML experiment

- Binance returned 8,616 continuous closed hourly candles per asset for BTCUSDT, ETHUSDT, and SOLUSDT from 2025-12-01 through 2026-11-24 UTC. The three validation folds ended before 2026-10-01 UTC. The 1,320 hours per asset from 2026-10-01 through 2026-11-24 UTC stayed reserved.
- Twenty-six comparisons were recorded across two validation attempts. The second added lower entry thresholds after the first validation run. Its paired block-bootstrap comparison accounted for all 26 recorded trials. No candidate qualified. The holdout was kept sealed.
- At a 0.35 threshold the ensemble completed 37 simulated trades across the three validation folds and recorded a compounded equal-weight log-return measure of −0.35% at ordinary costs and −0.59% under higher costs. The local report includes each asset and fold separately. The research models were not activated.
- The leakage tests change future candles, shift the entry open, perturb scaler inputs after training, and check the chronological gaps. The new shadow promotion policy requires 30 completed trades, a positive lower bootstrap bound, and cost stress. Verification exercised the Binance smoke separately and checked the bilingual shadow interface with an insufficient-history case.

## Strategy diagnostics before another ML round

- Phase 1 compared BTC, ETH and SOL across the same three validation folds. The original rules closed 227 trades. Across the separate asset/fold simulations, closed trades earned about 318 USDT before 454 USDT in modeled fees and 227 USDT in spread/slippage. Trailing-stop exits accounted for the largest realized loss group.
- Phase 2 kept the technical entry signals fixed. The original, 3-bar and 6-bar exit rules returned −1.21%, −2.69%, and −1.97% respectively using the study's compounded equal-weight log-return measure. Under higher costs the results were −2.64%, −4.79%, and −3.77%. Replaying the same 227 completed entry opportunities also placed both capped exit rules below the original rule. Neither qualified.
- Phase 3 retained the original exits. The trend filter improved all three folds and closed 130 trades, but returned −0.23% at normal costs and −1.04% with higher costs. The low-volatility filter and combined filter also failed the selection criteria. Across this and the pooled model study the local ledger recorded 31 attempted comparisons. The reserved window remained sealed, and no candidate advanced to the new training or shadow phases.
- The follow-up tested three predeclared ways to reduce costly entries in the same validation folds. The combined 12-hour cooldown and ATR cost floor improved all three folds against both references and closed 68 trades, with a return of +0.23% at ordinary costs and −0.20% under stress. Its adjusted lower bound versus the trend reference was −1.43% at ordinary costs. None of the three candidates qualified. The local ledger rose to 37 comparisons and the holdout stayed sealed.

## Prospective strategy study

- Started 2026-12-01 at 14:12 Thailand time. Verified a live Binance connection with fresh quotes for BTC, ETH and SOL. At initial verification the study had no post-start hourly signals or fills.
- One market-data runner supplies separate original, candidate and higher-cost ledgers. Tests verify shared quote evidence, simulated latency, distinct fees, restart persistence, stale status and a single frozen decision at the minimum sample. The offline suite passed 52 tests with two opt-in provider tests skipped, and the frontend production build passed.
