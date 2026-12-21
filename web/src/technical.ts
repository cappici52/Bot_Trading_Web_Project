import type { Bar } from './api'

export const frames = ['5m', '15m', '1h', '4h', '1d'] as const
export type Frame = typeof frames[number]
const minutes = { '5m': 5, '15m': 15, '1h': 60, '4h': 240, '1d': 1440 }

// Only the uninterrupted suffix can contribute to the most recent indicators.
export function closedBars(bars: Bar[], frame: Frame, now: number) {
  const width = minutes[frame] * 60000
  const source = width < 3600000 ? 60000 : width
  const rows = bars.filter(b => b.time + source <= now)
  let start = rows.length - 1
  while (start > 0 && rows[start].time - rows[start - 1].time === source) start--
  const result: Bar[] = []
  for (let i = Math.max(0, start); i + width / source <= rows.length; i++) {
    const bar = rows[i]
    if (bar.time % width) continue
    const group = rows.slice(i, i + width / source)
    result.push({ ...bar, close: group[group.length - 1].close,
      high: Math.max(...group.map(b => b.high)), low: Math.min(...group.map(b => b.low)),
      volume: group.reduce((sum, b) => sum + b.volume, 0) })
  }
  return result
}

export function analyse(bars: Bar[]) {
  let up = 0, down = 0, range = 0
  const rsi: {time: number; value: number}[] = []
  for (let i = 1; i < bars.length; i++) {
    const previous = bars[i - 1].close
    const { time, close, high, low } = bars[i]
    const delta = close - previous
    const smooth = (last: number, next: number) => i <= 14 ? last + next / 14 : (13 * last + next) / 14
    up = smooth(up, Math.max(delta, 0))
    down = smooth(down, Math.max(-delta, 0))
    range = smooth(range, Math.max(high, previous) - Math.min(low, previous))
    if (i >= 14) rsi.push({ time, value: up + down ? 100 * up / (up + down) : 50 })
  }
  const ema = (period: number) => bars.reduce((avg, b) => avg + 2 * (b.close - avg) / (period + 1), bars[0].close)
  const recent = bars.slice(-20)
  const close = bars[bars.length - 1]?.close
  const fast = bars.length >= 50 ? ema(20) : null
  const slow = bars.length >= 50 ? ema(50) : null
  const trend = fast == null || slow == null ? null : close > fast && fast > slow ? 'Bullish'
    : close < fast && fast < slow ? 'Bearish' : 'Mixed'
  return { bars, trend, rsi, atr: rsi.length ? range : null,
    support: recent.length === 20 ? Math.min(...recent.map(b => b.low)) : null,
    resistance: recent.length === 20 ? Math.max(...recent.map(b => b.high)) : null }
}

export function correlation(a: Bar[], b: Bar[], size = 48) {
  const x = a.slice(-size - 1), y = b.slice(-size - 1)
  if (x.length !== size + 1 || y.length !== x.length ||
    x.some((v,i) => v.time !== y[i].time || (i && v.time-x[i-1].time !== 3600000))) return null
  const centered = (rows: Bar[]) => {
    const r = rows.slice(1).map((v,i) => Math.log(v.close/rows[i].close))
    const mean = r.reduce((s,v)=>s+v,0)/size
    return r.map(v => v-mean)
  }
  const left=centered(x), right=centered(y)
  const dot = (p:number[], q:number[]) => p.reduce((s,v,i)=>s+v*q[i],0)
  const denom = Math.sqrt(dot(left,left)*dot(right,right))
  return denom > 0 ? dot(left,right)/denom : null
}
