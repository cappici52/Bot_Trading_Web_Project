import { useEffect, useRef } from 'react'
import {
  CandlestickSeries, ColorType, createChart, HistogramSeries, LineStyle,
  type IChartApi, type IPriceLine, type ISeriesApi, type UTCTimestamp,
} from 'lightweight-charts'
import type { Bar } from './api'
import { useLocale } from './locale'

export function MarketChart({ bars, symbol, mark }: { bars: Bar[]; symbol: string; mark: number | null }) {
  const { locale, t } = useLocale()
  const container = useRef<HTMLDivElement>(null)
  const chart = useRef<IChartApi | null>(null)
  const candles = useRef<ISeriesApi<'Candlestick'> | null>(null)
  const volume = useRef<ISeriesApi<'Histogram'> | null>(null)
  const priceLine = useRef<IPriceLine | null>(null)
  const displayed = useRef('')

  useEffect(() => {
    if (!container.current) return
    const instance = createChart(container.current, {
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: '#111a1e' }, textColor: '#92a5ab', fontFamily: 'system-ui', attributionLogo: true },
      grid: { vertLines: { color: '#1d2a30' }, horzLines: { color: '#1d2a30' } },
      rightPriceScale: { borderColor: '#25353c', scaleMargins: { top: 0.08, bottom: 0.23 } },
      timeScale: { borderColor: '#25353c', timeVisible: true, secondsVisible: false, rightOffset: 4 },
      crosshair: { vertLine: { color: '#536d72' }, horzLine: { color: '#536d72' } },
    })
    chart.current = instance
    candles.current = instance.addSeries(CandlestickSeries, {
      upColor: '#5ce6b5', downColor: '#ed8188', borderVisible: false,
      wickUpColor: '#5ce6b5', wickDownColor: '#ed8188', lastValueVisible: false, priceLineVisible: false,
    })
    volume.current = instance.addSeries(HistogramSeries, {
      priceScaleId: '', priceFormat: { type: 'volume' }, lastValueVisible: false, priceLineVisible: false,
    })
    volume.current.priceScale().applyOptions({ scaleMargins: { top: 0.83, bottom: 0 } })
    displayed.current = ''
    return () => {
      instance.remove()
      chart.current = null
      candles.current = null
      volume.current = null
      priceLine.current = null
    }
  }, [])

  useEffect(() => {
    chart.current?.applyOptions({ localization: { locale } })
  }, [locale])

  useEffect(() => {
    candles.current?.setData(bars.map(bar => ({ ...bar, time: (bar.time / 1000) as UTCTimestamp })))
    volume.current?.setData(bars.map(bar => ({
      time: (bar.time / 1000) as UTCTimestamp, value: bar.volume,
      color: bar.close >= bar.open ? '#2c695a' : '#683d47',
    })))
    if (bars.length && displayed.current !== symbol) {
      chart.current?.timeScale().fitContent()
      displayed.current = symbol
    }
  }, [bars, symbol])

  useEffect(() => {
    const series = candles.current
    if (!series) return
    if (mark === null && priceLine.current) {
      series.removePriceLine(priceLine.current)
      priceLine.current = null
    } else if (mark !== null) {
      if (priceLine.current) priceLine.current.applyOptions({ price: mark, title: t('Live') })
      else priceLine.current = series.createPriceLine({ price: mark, color: '#62e8bb',
        lineWidth: 1, lineStyle: LineStyle.SparseDotted, axisLabelVisible: true, title: t('Live') })
    }
  }, [mark, symbol, t])

  return <div className="chart-area">
    <div ref={container} className="h-full w-full" />
    {!bars.length && <div className="chart-empty">{t('No historical candles for {symbol}', { symbol })}</div>}
  </div>
}
