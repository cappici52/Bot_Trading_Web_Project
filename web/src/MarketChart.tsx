import {priceDigits} from './priceDigits'
import { useEffect, useRef } from 'react'
import {
  CandlestickSeries, ColorType, createChart, HistogramSeries, LineSeries, LineStyle,
  type IChartApi, type IPriceLine, type ISeriesApi, type UTCTimestamp, type AutoscaleInfo,
} from 'lightweight-charts'
import type { Bar } from './api'
import { useLocale } from './locale'

type Options = {
  bars: Bar[]; symbol: string; mark: number | null
  oscillator?: {time: number; value: number}[]
  showVolume?: boolean; fit?: number
  fitLevels?: boolean
  levels?: {title: string; price: number; color: string}[]
}
export function MarketChart({ bars, symbol, mark, oscillator, showVolume = true, fit, levels, fitLevels }: Options) {
  const withRsi = !!oscillator
  const line = useRef<ISeriesApi<'Line'> | null>(null)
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
      layout: { background: { type: ColorType.Solid, color: '#111620' }, textColor: '#a0acc0', fontFamily: 'system-ui', attributionLogo: true },
      grid: { vertLines: { color: '#1c2330' }, horzLines: { color: '#1c2330' } },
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
    if (withRsi) {
      line.current = instance.addSeries(LineSeries, { color: '#52c6ff', lineWidth: 2,
        priceLineVisible: false, title: 'RSI 14', autoscaleInfoProvider: () => ({ priceRange: { minValue: 0, maxValue: 100 } }),
      }, 1)
      instance.panes()[0].setStretchFactor(3)
      for (const price of [30, 50, 70]) line.current.createPriceLine({
        price, color: price === 50 ? '#65738a' : price === 70 ? '#dc5366' : '#19bb92',
        lineStyle: LineStyle.Dotted, lineWidth: 1, axisLabelVisible: false,
      })
    }
    displayed.current = ''
    return () => {
      instance.remove()
      chart.current = null
      candles.current = null
      volume.current = null
      priceLine.current = null
      line.current = null
    }
  }, [withRsi])

  useEffect(() => {
    line.current?.setData((oscillator ?? []).map(p => ({time: (p.time / 1000) as UTCTimestamp, value: p.value})))
  }, [oscillator])
  useEffect(()=>{
    const precision=priceDigits(symbol)
    candles.current?.applyOptions({priceFormat:{type:'price',precision,minMove:10**-precision}})
  },[symbol,withRsi])
  useEffect(() => { volume.current?.applyOptions({visible: showVolume}) }, [showVolume, withRsi])
  useEffect(() => { chart.current?.timeScale().fitContent() }, [fit])
  // Quotes can replace the parent plan object without changing any line.
  const levelKey=JSON.stringify(levels??[])
  useEffect(() => {
    const series = candles.current
    if (!series) return
    const levels:NonNullable<Options['levels']>=JSON.parse(levelKey)
    if (fitLevels) series.applyOptions({autoscaleInfoProvider:(original:()=>AutoscaleInfo|null)=>{
      const range=original()
      if (!range?.priceRange) return range
      const prices=levels.map(level=>level.price)
      return {...range,priceRange:{
        minValue:Math.min(range.priceRange.minValue,...prices),
        maxValue:Math.max(range.priceRange.maxValue,...prices)
      }}
    }})
    const drawn = levels.map(level => series.createPriceLine({...level, lineWidth: 1, lineStyle: LineStyle.Dashed}))
    return () => { if (candles.current === series) drawn.forEach(item => series.removePriceLine(item)) }
  }, [levelKey, withRsi, fitLevels])

  useEffect(() => {
    chart.current?.applyOptions({ localization: { locale } })
  }, [locale, withRsi])

  useEffect(() => {
    candles.current?.setData(bars.map(bar => ({ ...bar, time: (bar.time / 1000) as UTCTimestamp })))
    volume.current?.setData(bars.map(bar => ({
      time: (bar.time / 1000) as UTCTimestamp, value: bar.volume,
      color: bar.close >= bar.open ? '#2c695a' : '#683d47',
    })))
    if (bars.length && displayed.current !== symbol) {
      if (fit != null && bars.length > 100) {
        chart.current?.timeScale().setVisibleLogicalRange({ from: bars.length - 100, to: bars.length + 3 })
      } else chart.current?.timeScale().fitContent()
      displayed.current = symbol
    }
  }, [bars, symbol, withRsi, fit])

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
  }, [mark, symbol, t, withRsi])

  return <div className="chart-area">
    <div ref={container} className="h-full w-full" />
    {!bars.length && <div className="chart-empty">{t('No historical candles for {symbol}', { symbol })}</div>}
  </div>
}
