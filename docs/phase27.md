# Phase 27 research plan · version 1

Frozen before fetching the new spot cohort. Historical research only.

## Evidence and scope

- [Liu, Tsyvinski and Wu, Common Risk Factors in Cryptocurrency](https://www.nber.org/papers/w25882) motivates testing relative momentum. Their factor evidence does not establish a profitable long-only Binance strategy after costs.
- [Do risk preferences drive momentum in cryptocurrencies?](https://www.sciencedirect.com/science/article/pii/S1544612324015605) highlights heterogeneous momentum and sample selection. These convenience panels do not reconstruct a point-in-time exchange universe. Listing and survival bias remain.
- [Cont, Kukanov and Stoikov](https://arxiv.org/abs/1011.6402) study short-horizon order book events on US equities. Our daily taker-volume imbalance omits cancellations and resting orders. Treat it as a separate hypothesis.
- [Binance public archives](https://github.com/binance/binance-public-data) and [market data only REST](https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md) supply public data for local analysis where permitted. Use BTCUSDT perpetual funding as a market indicator only. No derivatives trades or inferred historical depth. No other external providers, scraping, account or redistribution.

## Fixed comparisons

Use the previous 50 pairs for exploration. Hold out CHZ COTI DENT HOT IOST IOTX LRC MANA STORJ ZEN versus USDT, absent from the previous 50. Both panels cover the same market, with a shared BTC funding signal. They do not establish temporal independence. No replacement of incomplete symbols or adaptive parameter search.

Monday opens from 2022-01-03 through liquidation on 2024-06-10 UTC, before known Phase 26 panel losses of coverage. Use only completed daily bars with a full day of implementation lag. Require median daily quote volume ≥1M USDT over 30 days. Assign one third per selected pair with unused capital in cash. Compare four rules

1. Highest 28-day close returns.
2. Same ranking only when over half of eligible pairs have positive 28-day returns.
3. Highest seven-day net aggressive buy share.
4. Momentum only if the latest three settled BTC funding rates average ≤0.01% per eight hours. Disable this comparison on insufficient history.

Compare equal initial weights held without rebalancing, BTC held, and idle USDT at zero yield. Mark daily, charge 15 bp per side on actual traded value including initial buys and terminal sales, stress at 22.5 bp per side. Report cross-sectional Spearman association with next weekly open returns and paired four-week block bootstrap of weekly excess over equal hold (10,000 draws, 2.5% / 4 lower tail). Require positive net and stress, beating both holds, positive adjusted bound and daily drawdown ≤12% in both panels to justify further prospective research. No automatic promotion. Cache the first successful report. Reject missing prices instead of forward-filling.

## สรุปภาษาไทย

กำหนด 4 วิธีและเกณฑ์ก่อนเปิดข้อมูล 10 คู่ใหม่ ใช้ข้อมูลย้อนหลังคนละเหรียญในช่วงเดียวกัน จึงยังมีอคติจากการคัดเลือกและสภาพตลาดร่วมกัน ทดสอบแรงส่ง การกรองด้วยสัดส่วนคู่ที่ปรับขึ้น แรงซื้อเชิงรุก และอัตรา funding ของ BTC เทียบการซื้อถือและเงินสด หักต้นทุนตามมูลค่าที่ซื้อขายจริง ไม่ส่งคำสั่งและไม่ปรับเกณฑ์ตามผลที่เห็น
