import { useCallback, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Activity, CandlestickChart, CircleStop, FlaskConical, Settings2, Wallet } from 'lucide-react'
import { api, format, timestamp, type Bar, type Settings, type State } from './api'
import { MarketChart } from './MarketChart'
import { Orders } from './Orders'
import { AccountCards, Fills, Positions } from './Portfolio'
import { ResearchPage } from './Research'
import { SettingsPage } from './Settings'
import './style.css'

const tabs = [
  { label: 'Markets', Icon: CandlestickChart, description: 'Live market data, signals and simulated execution' },
  { label: 'Portfolio', Icon: Wallet, description: 'Virtual balances, exposure and fill history' },
  { label: 'Research', Icon: FlaskConical, description: 'Historical backtests and out-of-sample performance' },
  { label: 'Settings', Icon: Settings2, description: 'Virtual capital, automation and risk controls' },
] as const

function App() {
  const [tab, setTab] = useState<typeof tabs[number]['label']>('Markets')
  const [state, setState] = useState<State | null>(null)
  const [symbol, setSymbol] = useState('BTCUSDT')
  const [history, setHistory] = useState<{ symbol: string; bars: Bar[] } | null>(null)
  const [connectionError, setConnectionError] = useState('')
  const [feedback, setFeedback] = useState<{ text: string; error: boolean } | null>(null)
  const [busy, setBusy] = useState(false)
  const requestGeneration = useRef(0)
  const refresh = useCallback(async (signal?: AbortSignal) => {
    const generation = ++requestGeneration.current
    try {
      const next = await api<State>('/state', { signal })
      if (generation === requestGeneration.current) {
        setState(next)
        setConnectionError('')
      }
    } catch {
      if (!signal?.aborted && generation === requestGeneration.current) {
        setConnectionError('Local backend unreachable. Check the startup terminal.')
      }
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    let timer: number
    async function poll() {
      await refresh(controller.signal)
      if (!controller.signal.aborted) timer = window.setTimeout(poll, 1000)
    }
    void poll()
    return () => { controller.abort(); window.clearTimeout(timer) }
  }, [refresh])

  const selected = state?.assets.find(asset => asset.symbol === symbol)
  const candleTime = selected?.signal?.time
  useEffect(() => {
    if (tab !== 'Markets') return
    const controller = new AbortController()
    let timer: number
    async function load() {
      try {
        const bars = await api<Bar[]>(`/bars?symbol=${encodeURIComponent(symbol)}&limit=180`, { signal: controller.signal })
        if (!controller.signal.aborted) setHistory({ symbol, bars })
      } catch {
        if (!controller.signal.aborted) setHistory(null)
      }
      if (!controller.signal.aborted) timer = window.setTimeout(load, 15_000)
    }
    void load()
    return () => { controller.abort(); window.clearTimeout(timer) }
  }, [symbol, tab, candleTime])

  async function mutate(path: string, method: string, body: object, message: string) {
    setBusy(true)
    setFeedback(null)
    try {
      await api(path, { method, body: JSON.stringify(body) })
      await refresh()
      setFeedback({ text: message, error: false })
      return true
    } catch (error) {
      setFeedback({ text: error instanceof Error ? error.message : 'Local request failed.', error: true })
      return false
    } finally {
      setBusy(false)
    }
  }

  const active = tabs.find(item => item.label === tab)!
  const liveCount = state?.assets.filter(asset => asset.price !== null).length ?? 0
  return <div className="app">
    <aside className="sidebar">
      <div className="brand"><div className="brand-icon"><Activity size={24} /></div><div><strong>Paper Desk</strong><span>Local trading terminal</span></div></div>
      <nav aria-label="Workspace" className="navigation">
        {tabs.map(({ label, Icon }) => <button key={label} aria-current={tab === label ? 'page' : undefined}
          onClick={() => { setTab(label); setFeedback(null) }} className={tab === label ? 'active' : ''}><Icon size={19} /><span>{label}</span></button>)}
      </nav>
      <div className="sidebar-footer"><span className="status-dot" />Local simulation</div>
    </aside>
    <main className="workspace">
      <header className="workspace-header">
        <div><h1>{tab}</h1><p>{active.description}</p></div>
        <div className="header-actions">
          <span className={`tag ${liveCount && !connectionError ? 'tag-live' : ''}`}>{connectionError ? 'Backend offline' : `${liveCount} live feeds`}</span>
          <button className="button emergency" disabled={!state || busy || !!connectionError}
            onClick={() => state && void mutate('/halt', 'POST', { halted: !state.halted }, state.halted ? 'Paper trading resumed.' : 'Emergency stop is active.')}>
            <CircleStop size={17} />{state?.halted ? 'Resume trading' : 'Emergency stop'}
          </button>
        </div>
      </header>
      {connectionError && <p className="error" role="alert">{connectionError}</p>}
      {feedback && <p className={feedback.error ? 'error' : 'success'} role={feedback.error ? 'alert' : 'status'}>{feedback.text}</p>}
      {!state && !connectionError && <p className="panel empty" role="status">Connecting to the local backend…</p>}
      {state && !connectionError && <>
        {(tab === 'Markets' || tab === 'Portfolio') && <AccountCards state={state} />}
        {tab === 'Markets' && selected && <>
          <div className="market-grid">
            <section className="panel watchlist">
              <div className="panel-heading"><h2>Watchlist</h2></div>
              {[...new Set(state.assets.map(asset => asset.category))].map(group => <div key={group} className="watch-group">
                <h3>{group}</h3>
                {state.assets.filter(asset => asset.category === group).map(asset => <button
                  key={asset.symbol} onClick={() => { setSymbol(asset.symbol); setFeedback(null) }}
                  className={`watch-row ${asset.symbol === symbol ? 'selected' : ''}`} aria-pressed={asset.symbol === symbol}>
                  <span><strong>{asset.symbol}</strong><small>{asset.label}</small></span>
                  <span className="watch-value"><strong>{format(asset.price)}</strong>
                    <small className={asset.price !== null ? 'positive' : ''}>{asset.price !== null ? 'Live' : 'Unavailable'}</small></span>
                </button>)}
              </div>)}
            </section>
            <section className="panel chart-panel">
              <div className="chart-header">
                <div><h2>{selected.symbol}</h2><p className="hint">{selected.label} · {selected.provider ?? 'No provider'}</p></div>
                <div className="chart-price"><strong>{format(selected.price)} {selected.price !== null && selected.currency}</strong>
                  <p className="hint" title={selected.time ? timestamp(selected.time) : undefined}>{selected.status}</p></div>
              </div>
              <div className="chart-caption"><span>Closed 1-minute candles · UTC</span><span>Volume</span></div>
              <MarketChart symbol={symbol} mark={selected.price} bars={history?.symbol === symbol ? history.bars : []} />
              <div className="chart-footer hint"><span>Live line reflects the latest fresh trade</span><a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">TradingView Lightweight Charts™ © 2025 TradingView, Inc.</a></div>
            </section>
            <Orders asset={selected} state={state} busy={busy}
              submit={side => void mutate('/orders', 'POST', { symbol, side }, `${side} paper order accepted.`)} />
          </div>
          <Positions state={state} />
        </>}
        {tab === 'Portfolio' && <><Positions state={state} /><Fills state={state} /></>}
        {tab === 'Research' && <ResearchPage assets={state.assets} initial={symbol} />}
        {tab === 'Settings' && <SettingsPage settings={state.settings} busy={busy}
          save={(next: Settings) => mutate('/settings', 'PUT', next, 'Settings saved locally.')} />}
      </>}
    </main>
  </div>
}

createRoot(document.getElementById('root')!).render(<App />)
