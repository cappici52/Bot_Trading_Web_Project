import { useEffect, useRef } from 'react'
import { ColorType, createChart, LineSeries, type UTCTimestamp } from 'lightweight-charts'
import type { CurvePoint } from './api'
import { useLocale } from './locale'

export function ResearchCurve({ curve, metric }: { curve: CurvePoint[]; metric: 'equity' | 'drawdown_pct' }) {
  const target = useRef<HTMLDivElement>(null)
  const { locale, t, format } = useLocale()
  useEffect(() => {
    const container = target.current
    if (!container) return
    const chart = createChart(container, {
      autoSize: true,
      localization: { locale, priceFormatter: (value: number) => metric === 'drawdown_pct' ? `${format(value)}%` : format(value) },
      timeScale: { timeVisible: true },
      layout: { background: { type: ColorType.Solid, color: '#111a1e' }, textColor: '#a2b3b7', attributionLogo: true },
      grid: { vertLines: { color: '#26353b' }, horzLines: { color: '#26353b' } },
    })
    const line = chart.addSeries(LineSeries, { color: metric === 'equity' ? '#75ebc0' : '#f19aa0', lineWidth: 2 })
    line.setData(curve.map(point => ({ time: point.time / 1000 as UTCTimestamp, value: point[metric] })))
    chart.timeScale().fitContent()
    return () => chart.remove()
  }, [curve, format, locale, metric])
  return <div ref={target} className="h-56 min-w-0 w-full overflow-hidden" aria-label={t(metric === 'equity' ? 'Equity curve' : 'Drawdown curve')} />
}
