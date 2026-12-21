import { useEffect, useMemo, useState } from 'react'
import { Maximize, RefreshCw } from 'lucide-react'
import { api, type Asset, type Bar, type State } from './api'
import { analyse, closedBars, frames, type Frame } from './technical'
import { MarketChart } from './MarketChart'
import { TradePlan } from './TradePlan'
import { SetupWatch, FedNews } from './SetupWatch'
import { scan, period, type ScanFrame } from './scan'
import { useLocale } from './locale'

type Readings = Record<Frame, ReturnType<typeof analyse>>
export function Terminal({ asset, state, select, simulate }: {
  asset: Asset; state: State; select: (symbol: string) => void; simulate: () => void
}) {
  const { t, format, timestamp } = useLocale()
  const [frame, setFrame] = useState<Frame>('1h')
  const [scanFrame, setScanFrame] = useState<ScanFrame>('1h')
  const [overlay, setOverlay] = useState('')
  const [, tick] = useState(0)
  useEffect(() => {
    const timer = window.setInterval(() => tick(n => n + 1), 1000)
    return () => window.clearInterval(timer)
  }, [])
  const [rsi, setRsi] = useState(true)
  const [volume, setVolume] = useState(true)
  const [levels, setLevels] = useState(false)
  const [fit, setFit] = useState(0)
  const [revision, refresh] = useState(0)
  const [history, setHistory] = useState<{symbol: string; values: Readings}>()
  const {symbol, last_candle} = asset
  useEffect(() => {
    const controller = new AbortController()
    let timer: number
    async function read() {
      const sources = ['1m','1h','4h','1d']
      const data = await Promise.all(sources.map(timeframe =>
        api<Bar[]>('/bars?symbol=' + encodeURIComponent(symbol) + '&timeframe=' + timeframe + '&limit=1000',
          {signal: controller.signal}).catch(() => [])))
      if (controller.signal.aborted) return
      const now = Date.now()
      const values = Object.fromEntries(frames.map(key => [key,
        analyse(closedBars(data[Math.max(0, sources.indexOf(key))], key, now))])) as Readings
      setHistory({symbol, values})
      timer = window.setTimeout(read, 60000)
    }
    void read()
    return () => {controller.abort(); window.clearTimeout(timer)}
  }, [symbol, last_candle, revision])
  const values = history?.symbol === symbol ? history.values : undefined
  const row = values?.[frame]
  const now = Date.now()
  const plans = scan(asset, state, values?.[scanFrame], scanFrame, now)
  const active = plans.find(p => p.id === overlay)
  const seconds = Math.ceil((period[scanFrame] - now % period[scanFrame]) / 1000)
  const last = row?.bars.at(-1)
  const lines = useMemo(() => active ? [
    {price: active.entry, title: t('Entry'), color: '#ffc358'},
    {price: active.stop, title: 'SL', color: '#fc6579'},
    {price: active.tp1, title: 'TP1', color: '#1cc99c'},
    {price: active.tp2, title: 'TP2', color: '#1cc99c'},
  ] : levels && row?.support != null && row.resistance != null ? [
    {price: row.support, title: t('Support'), color: '#1cc99c'},
    {price: row.resistance, title: t('Resistance'), color: '#fc6579'},
  ] : [], [levels, row, t, active?.id])
  const current = asset.price != null
  return <>
    <section className="panel terminal">
      <div className="desk-row">
        <select aria-label={t('Find a symbol')} value={symbol} onChange={e => select(e.target.value)}>
          {state.assets.map(a => <option key={a.symbol} value={a.symbol}>{a.symbol} · {t(a.label)}</option>)}
        </select>
        <span className={current ? 'tag tag-live' : 'tag'}>{current ? asset.provider : t('Unavailable')}</span>
        <strong className="positive">{format(asset.price)} {current && asset.currency}</strong>
        <span>RSI <b className="sky">{format(row?.rsi.at(-1)?.value)}</b></span><span>ATR <b>{format(row?.atr)}</b></span>
        <div className="desk-tools">
          <button aria-pressed={volume} onClick={() => setVolume(!volume)}>{t('Volume')}</button>
          <button aria-pressed={rsi} onClick={() => setRsi(!rsi)}>RSI</button>
          {frames.map(f => <button key={f} className="period" aria-pressed={f === frame} onClick={() => setFrame(f)}>{f}</button>)}
        </div>
      </div>
      <div className="desk-row hint">
        <label><input type="checkbox" checked={levels && !active} onChange={e => {setOverlay(''); setLevels(e.target.checked)}} /> {t('Support / resistance (20 bars)')}</label>
        {active && <button onClick={() => setOverlay('')}>{active.side} {active.frame} · {active.zone} ×</button>}
        <span>{t('Bid / ask')} · {format(asset.quote?.bid)} / {format(asset.quote?.ask)}</span>
        <span className="ms-auto">{t('Last closed bar opened')} · {last ? timestamp(last.time) : '—'}</span>
        <button onClick={() => refresh(n => n + 1)} aria-label={t('Refresh chart')}><RefreshCw size={14}/></button>
        <button onClick={() => setFit(n => n + 1)}><Maximize size={13}/> {t('Fit chart')}</button>
      </div>
      {row ? <MarketChart symbol={symbol + ' · ' + frame} bars={row.bars} mark={asset.price}
        showVolume={volume} oscillator={rsi ? row.rsi : undefined} levels={lines} fit={fit} />
        : <p className="empty">{t('Reading candles…')}</p>}
      <div className="chart-footer hint"><span>{t('Closed bars only')} · UTC · {row?.bars.length ?? 0} {rsi && ' · Wilder RSI(14)  70 / 50 / 30'}</span>
        <a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">TradingView Lightweight Charts™ © 2025 TradingView, Inc.</a></div>
    </section>
    <SetupWatch key={symbol} symbol={symbol} frame={scanFrame} plans={plans} selected={overlay} seconds={seconds}
      change={f => {setScanFrame(f); setOverlay('')}} show={id => {
        setOverlay(id)
        if (id) {
          setFrame(scanFrame)
          document.querySelector('.terminal')?.scrollIntoView({block:'start'})
        }
      }} />
    <div className="desk-lower">
      <section className="panel">
        <div className="panel-heading"><h2>{t('Trend by timeframe')}</h2><span className="hint">EMA 20 / 50</span></div>
        <div className="table-scroll"><table><thead><tr><th>TF</th><th>{t('Direction')}</th><th>RSI</th><th>ATR</th><th>{t('Support')}</th><th>{t('Resistance')}</th></tr></thead>
          <tbody>{frames.map(f => {
            const m = values?.[f]
            return <tr key={f} className={frame === f ? 'desk-active' : ''}><th><button onClick={() => setFrame(f)}>{f}</button></th>
              <td className={m?.trend === 'Bullish' ? 'positive' : m?.trend === 'Bearish' ? 'negative' : ''}>{m?.trend ? t(m.trend) : '—'}</td>
              <td>{format(m?.rsi.at(-1)?.value)}</td><td>{format(m?.atr)}</td><td>{format(m?.support)}</td><td>{format(m?.resistance)}</td></tr>
          })}</tbody></table></div>
        <p className="hint p-3">{t('A dash means insufficient contiguous history. Chart intervals do not change the bot.')}</p>
      </section>
      <div className="grid content-start gap-3">
        {asset.trade_plan && <TradePlan key={symbol} asset={asset} offline={false} mode={state.bot_mode} />}
        <button className="button primary" onClick={simulate}>{t('Open simulation')} · {symbol}</button>
      </div>
    </div>
    <FedNews />
  </>
}
