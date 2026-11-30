# Market data providers

The application uses provider data on one local computer for personal paper research. Source code and metadata may be shared through Git. Market data files, stored quotes, replay captures and credentials stay outside Git. All fills are internal simulations.

| Venue | Phase 1 decision | Eligibility and coverage |
| --- | --- | --- |
| Binance Spot public market-data API | BTC/USDT and ETH/USDT, with the existing SOL/USDT watchlist retained | The provider documents the market-data-only production WebSocket and REST domains for public access. Both BTC and ETH timestamped depth streams answered from the workspace network. No account, authentication or paid tier is used. This applies only to the documented public endpoints and personal local use. It grants no redistribution or broker access. |
| Binance TH | Evaluated as a separately sourced alternative | REST answered for BTC/ETH. The combined WebSocket acknowledged the subscription, but produced no BTC/ETH depth messages during the read-only probe. TH data is not mixed with Binance Spot history. |
| Alpaca Basic IEX | Integration parked until Phase 9 | IEX is an exchange-specific feed. Confirm free access, market-data-only credential scope, session calendar and terms for the account before enabling. |
| XAU/USD and SET | Unavailable | No verified free authorized real-time feed for these instruments is configured. GLD/IAU will be labeled Gold ETFs in Phase 9. |

[Binance market-data-only endpoints](https://developers.binance.com/en/docs/products/spot/faqs/market_data_only) · [Binance Spot streams](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~/) · [Binance terms](https://www.binance.com/en/terms) · [Binance TH API](https://www.binance.th/api-docs/en/) · [Alpaca Basic](https://docs.alpaca.markets/us/docs/about-market-data-api)

The Spot adapter uses one combined stream, reads a REST depth snapshot per symbol, and applies timestamped sequenced deltas. It verifies closed UTC candles for 1m, 1h, 4h and 1d before exposing a quote. All REST requests use timeouts. The socket is re-established with bounded backoff on gaps and disconnects, with a longer delay for a provider `Retry-After`, and stops on access denial. Quotes expire after five seconds and are cleared on disconnect. REST prices, old candles and fixture messages cannot enter the production execution path.
