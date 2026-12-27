import type { Asset, State } from './api'
import type { analyse } from './technical'

export const period = { '5m':300000,'15m':900000,'1h':3600000,'4h':14400000,'1d':86400000 }
export type ScanFrame = keyof typeof period
type Metrics = ReturnType<typeof analyse>

export function scan(asset: Asset, state: State, row: Metrics | undefined, frame: ScanFrame, now: number) {
  const q = asset.quote, rules = asset.limits, account = state.accounts.find(a => a.currency === asset.currency)
  const last = row?.bars.at(-1)
  const rsi = row?.rsi.at(-1)?.value
  const width = period[frame]
  if (asset.provider !== 'Binance' || !rules || !q || asset.feed_state !== 'REALTIME' ||
      now < q.received_at || now - q.received_at > 5000 || !(q.ask > q.bid && q.bid > 0) ||
      !row?.atr || !last || last.time !== Math.floor(now / width) * width - width ||
      rsi == null || !account?.equity || account.equity <= 0 || account.available == null) return []
  const equity = account.equity, available = account.available
  const window = row.bars.slice(-15)
  const high = Math.max(...window.map(b => b.high)), low = Math.min(...window.map(b => b.low))
  const {tick, step} = rules
  const round = (v: number) => Number((Math.round(v / tick) * tick).toFixed(8))
  const atr = row.atr
  const risk = Math.max(tick, round(atr))
  const s = state.settings
  const exposure = Math.max(0, equity - account.cash)
  const capital = Math.max(0, Math.min(available / (1 + s.fee_bps / 10000),
    equity * s.allocation_pct / 100, equity * s.max_exposure_pct / 100 - exposure))
  const result = []
  for (const side of ['BUY', 'SELL'] as const) {
    const buy = side === 'BUY', sign = buy ? 1 : -1
    const price = buy ? q.ask : q.bid
    const anchor = buy ? low : high
    for (const zone of [1, 2]) {
      const entry = round(anchor + sign * (zone === 1 ? Math.max(tick, atr / 2) : 0))
      const stop = round(entry - sign * risk)
      const tp1 = round(entry + sign * risk), tp2 = round(entry + sign * 2 * risk)
      if (Math.min(entry, stop, tp2) <= 0 || sign * ((low + high) / 2 - entry) <= 0) continue
      const distance = Math.abs(price - entry)
      const costs = (entry + Math.max(stop, tp2)) * (s.fee_bps + s.slippage_bps) / 10000 +
        Math.max(q.ask - q.bid, entry * s.spread_bps / 10000)
      const units = Math.min(capital / entry, equity * s.risk_per_trade_pct / 100 / (risk + costs), rules.maximum)
      const size = Number((Math.floor(units / step) * step).toFixed(8))
      const invalid = sign * ((buy ? q.bid : q.ask) - stop) <= 0
      const quantity = buy && !invalid && !state.halted && !account.risk_halted && !asset.pending &&
        state.positions.length < s.max_positions && !state.positions.some(p => p.symbol === asset.symbol) &&
        size >= rules.minimum && size * entry >= rules.notional && size > 0 ? size : null
      const checks = [
        {key: 'Within 0.25 ATR', pass: distance <= atr / 4, weight: 30},
        {key: buy ? 'RSI ≤ 45' : 'RSI ≥ 55', pass: buy ? rsi <= 45 : rsi >= 55, weight: 20},
        {key: buy ? 'Green close' : 'Red close', pass: sign * (last.close - last.open) > 0, weight: 20},
        {key: 'TP1 exceeds estimated costs', pass: risk > costs, weight: 15},
        {key: 'TP1 inside range', pass: buy ? tp1 <= high : tp1 >= low, weight: 15},
      ]
      const score = checks.reduce((n, c) => n + (c.pass ? c.weight : 0), 0)
      const confirmed = !invalid && score === 100
      const id = [asset.symbol, frame, last.time, side, zone, entry, stop].join(':')
      const inputs = [sign,zone,rsi,risk/entry,sign*(last.close-last.open)/risk,sign*(last.close-entry)/risk]
      result.push({id, side, zone, frame, entry, stop, tp1, tp2, distance, risk, costs, price, rsi, atr,inputs,
        quantity, loss: quantity && quantity * (risk + costs), equity, score, checks, invalid, confirmed,
        expires: last.time + 2 * width, ratio: (2 * risk - costs) / (risk + costs)})
    }
  }
  // Keep buttons in a stable order as quotes change during interaction.
  return result
}

export type Setup = ReturnType<typeof scan>[number]
