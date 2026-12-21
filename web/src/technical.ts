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

export function structure(bars: Bar[]) {
  const last = bars.at(-1), previous = bars.at(-2)
  if (!last || !previous) return 'Unavailable'
  if (previous.close < previous.open && last.close > last.open && last.close >= previous.open && last.open <= previous.close) return 'Bullish engulfing'
  if (previous.close > previous.open && last.close < last.open && last.close <= previous.open && last.open >= previous.close) return 'Bearish engulfing'
  if (last.high > previous.high && last.low > previous.low) return 'Higher high and low'
  if (last.high < previous.high && last.low < previous.low) return 'Lower high and low'
  return 'Inside or overlapping'
}

export function patterns(bars: Bar[]) {
  const recent = bars.slice(-100)
  const prior = recent.slice(-21,-1)
  const last = recent.at(-1)
  const low=Math.min(...prior.map(b=>b.low)), high=Math.max(...prior.map(b=>b.high))
  const sweep = prior.length < 20 || !last ? 'Unavailable' :
    last.low < low && last.close > low ? 'Low sweep' : last.high > high && last.close < high ? 'High sweep' : 'No sweep'
  const gaps: {low:number;high:number;side:string}[]=[]
  const pivots: {high:boolean;price:number}[]=[]
  recent.forEach((bar,i)=>{
    if(i<2) return
    const before=recent[i-2]
    if(bar.low>before.high && recent.slice(i+1).every(b=>b.low>before.high))
      gaps.push({low:before.high,high:bar.low,side:'BUY'})
    if(bar.high<before.low && recent.slice(i+1).every(b=>b.high<before.low))
      gaps.push({low:bar.high,high:before.low,side:'SELL'})
    if(i+2>=recent.length) return
    const neighbors=recent.slice(i-2,i+3).filter(x=>x!==bar)
    const peak=neighbors.every(b=>b.high<bar.high), trough=neighbors.every(b=>b.low>bar.low)
    if(peak===trough) return
    const price=peak?bar.high:bar.low
    const prev=pivots.at(-1)
    if(prev && prev.high===peak) prev.price=peak?Math.max(price,prev.price):Math.min(price,prev.price)
    else pivots.push({high:peak,price})
  })
  let harmonic='—'
  if(pivots.length>=4) {
    const [a,b,c,d]=pivots.slice(-4).map(p=>p.price)
    const retrace=Math.abs((c-b)/(b-a)), ratio=Math.abs((d-c)/(b-a))
    if(retrace>=.382 && retrace<=.886 && Math.abs(ratio-1)<=.1) harmonic=d<c?'Bullish AB=CD':'Bearish AB=CD'
  }
  return {sweep,gaps,harmonic}
}

export function efficiency(bars: Bar[]) {
  if (bars.length<15) return null
  const rows=bars.slice(-15)
  const path=rows.slice(1).reduce((n,b,i)=>n+Math.abs(b.close-rows[i].close),0)
  return path ? Math.abs(rows[14].close-rows[0].close)/path : 0
}
