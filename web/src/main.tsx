import {priceDigits} from './priceDigits'
import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Activity, CandlestickChart, CircleStop, FlaskConical, RadioTower, Settings2, Wallet } from 'lucide-react'
import { ForwardStudy, studyWarning, useStudy } from './ForwardStudy'
import { Simulation, useObservations, type Observation } from './Simulation'
import { NotebookPen, ChartNoAxesCombined } from 'lucide-react'
import { api, type Bar, type Settings, type State } from './api'
import { LocaleProvider, useLocale } from './locale'
import { MarketChart } from './MarketChart'
import { Orders } from './Orders'
import { AccountCards, Fills, OrderHistory, Positions } from './Portfolio'
import { PortfolioEquity } from './PortfolioEquity'
import { TradePlan } from './TradePlan'
import './style.css'
import {bridge,hub} from './navigation36'
const Offline113=lazy(()=>import('./Phase113'))
const Offline112=lazy(()=>import('./Phase112'))
const Offline111=lazy(()=>import('./Phase111'))
const Offline110=lazy(()=>import('./Phase110'))
const Offline109=lazy(()=>import('./Phase109'))
const offline113=new URLSearchParams(location.search).get('study')==='113'
const offline112=new URLSearchParams(location.search).get('study')==='112'
const offline111=new URLSearchParams(location.search).get('study')==='111'
const offline110=new URLSearchParams(location.search).get('study')==='110'
const offline109=new URLSearchParams(location.search).get('study')==='109'
const Offline108=lazy(()=>import('./Phase108'))
const offline108=new URLSearchParams(location.search).get('study')==='108'
const Hub36 = lazy(()=>import('./Hub36'))
bridge()

const ResearchPage = lazy(() => import('./Research').then(m=>({default:m.ResearchPage})))
const Terminal = lazy(() => import('./Terminal').then(m=>({default:m.Terminal})))
const Accuracy = lazy(() => import('./Accuracy').then(m=>({default:m.Accuracy})))
const League = lazy(() => import('./League').then(m=>({default:m.League})))
const AllocationForward = lazy(() => import('./AllocationForward').then(m=>({default:m.AllocationForward})))
const LossAudit = lazy(() => import('./LossAudit').then(m=>({default:m.LossAudit})))
const MacroDesk = lazy(() => import('./MacroDesk').then(m=>({default:m.MacroDesk})))
const SettingsPage = lazy(() => import('./Settings').then(m=>({default:m.SettingsPage})))
const Horizons = lazy(() => import('./Horizons'))
const Phase65 = lazy(() => import('./Phase65'))
const Phase64 = lazy(() => import('./Phase64'))
const Phase63 = lazy(() => import('./Phase63'))
const Phase62 = lazy(() => import('./Phase62'))
const Phase60 = lazy(() => import('./Phase60'))
const Phase59 = lazy(() => import('./Phase59'))
const Phase58 = lazy(() => import('./Phase58'))
const Phase57 = lazy(() => import('./Phase57'))
const Phase56 = lazy(() => import('./Phase56'))
const Phase55 = lazy(() => import('./Phase55'))
const Phase54 = lazy(() => import('./Phase54'))
const Phase53 = lazy(() => import('./Phase53'))
const Phase52 = lazy(() => import('./Phase52'))
const Phase51 = lazy(() => import('./Phase51'))
const Phase50 = lazy(() => import('./Phase50'))
const Phase49 = lazy(() => import('./Phase49'))
const Phase48 = lazy(() => import('./Phase48'))
const Phase47 = lazy(() => import('./Phase47'))
const Phase46 = lazy(() => import('./Phase46'))
const Intel45 = lazy(() => import('./Intel45'))
const Audit44 = lazy(() => import('./Audit44'))
const Regimes43 = lazy(() => import('./Regimes43'))
const Validation42 = lazy(() => import('./Validation42'))
const Rotation41 = lazy(() => import('./Rotation41'))
const Exits40 = lazy(() => import('./Exits40'))
const Allocation39 = lazy(() => import('./Allocation39'))
const Arena38 = lazy(() => import('./Arena38'))
const Forward37 = lazy(() => import('./Forward37'))
const News34 = lazy(() => import('./News34'))
const Scalp33 = lazy(() => import('./Scalp33'))
const Day32 = lazy(() => import('./Day32'))
const Swing31 = lazy(() => import('./Swing31'))
const Phase98 = lazy(() => import('./Phase98'))
const Phase97 = lazy(() => import('./Phase97'))
const Phase96 = lazy(() => import('./Phase96'))
const Phase95 = lazy(() => import('./Phase95'))
const Phase94 = lazy(() => import('./Phase94'))
const Phase93 = lazy(() => import('./Phase93'))
const Phase91 = lazy(() => import('./Phase91'))
const Phase90 = lazy(() => import('./Phase90'))
const Phase89 = lazy(() => import('./Phase89'))
const Phase88 = lazy(() => import('./Phase88'))
const Phase87 = lazy(() => import('./Phase87'))
const Phase86 = lazy(() => import('./Phase86'))
const Phase85 = lazy(() => import('./Phase85'))
const Phase84 = lazy(() => import('./Phase84'))
const Phase83 = lazy(() => import('./Phase83'))
const Phase82 = lazy(() => import('./Phase82'))
const Phase81 = lazy(() => import('./Phase81'))
const Phase80 = lazy(() => import('./Phase80'))
const Phase79 = lazy(() => import('./Phase79'))
const Phase78 = lazy(() => import('./Phase78'))
const Phase77 = lazy(() => import('./Phase77'))
const Phase75 = lazy(() => import('./Phase75'))
const Phase74 = lazy(() => import('./Phase74'))
const Phase73 = lazy(() => import('./Phase73'))
const Phase72 = lazy(() => import('./Phase72'))
const Phase71 = lazy(() => import('./Phase71'))
const Phase70 = lazy(() => import('./Phase70'))
const Phase69 = lazy(() => import('./Phase69'))
const Planner35 = lazy(() => import('./Planner35'))
const Lab30 = lazy(() => import('./Lab30'))
const Lab29 = lazy(() => import('./Lab29'))
const Lab28 = lazy(() => import('./Lab28'))
const Lab27 = lazy(() => import('./Lab27'))
const Lab26 = lazy(() => import('./Lab26'))
const Lab25 = lazy(() => import('./Lab25'))
const Scanner24 = lazy(() => import('./Scanner24'))
const Adaptive23 = lazy(() => import('./Adaptive23'))
const Portfolio22 = lazy(() => import('./Portfolio22'))
const Strategies21 = lazy(() => import('./Strategies21'))
const CostLab = lazy(() => import('./CostLab'))
const Research19 = lazy(() => import('./Research19'))
const EdgeStudy = lazy(() => import('./EdgeStudy'))
const MetaStudy = lazy(() => import('./MetaStudy'))
const tabs = [
  { label: 'Live Desk', Icon: ChartNoAxesCombined, description: 'Closed bars only' },
  { label: 'Markets', Icon: CandlestickChart, description: 'Live market data, signals and simulated execution' },
  { label: 'Macro & Journal', Icon: NotebookPen, description: 'Market notes stored on this computer' },
  { label: 'Portfolio', Icon: Wallet, description: 'Virtual balances, exposure and fill history' },
  { label: 'Research', Icon: FlaskConical, description: 'Historical backtests and out-of-sample performance' },
  { label: 'Shadow study', Icon: RadioTower, description: 'Hourly signals and simulated trading on Binance' },
  { label: 'Settings', Icon: Settings2, description: 'Virtual capital, automation and risk controls' },
] as const

function savedWatchlist(): string[] | null {
  try {
    const value = JSON.parse(localStorage.getItem('paper-desk-watchlist') ?? 'null')
    return Array.isArray(value) && value.every(item => typeof item === 'string') ? value : null
  } catch { return null }
}

function ReturnHome(){
  const {language}=useLocale()
  return <a className="return36" href={hub}><Activity size={16}/> Paper Desk · {language==='en'?'Overview':'ภาพรวม'} / 36</a>
}

function App() {
  const view = new URLSearchParams(location.search).get('view')
  const initial = location.hash==='#phase15'||view==='league'?'Markets':view==='portfolio'?'Portfolio':
    view==='shadow'?'Shadow study':view==='research'?'Research':view==='settings'?'Settings':'Live Desk'
  const { language, setLanguage, t, format, timestamp, status, error } = useLocale()
  const [tab, setTab] = useState<typeof tabs[number]['label']>(initial)
  const study = useStudy(tab === 'Shadow study')
  const observations = useObservations(tab === 'Markets' || tab === 'Live Desk')
  const [plot, setPlot] = useState<Observation>()
  const [simulationPage, setSimulationPage] = useState<'results'|'league'|'audit'|'accuracy'|'orders'|'forward'>(location.hash==='#phase15'?'forward':view==='league'?'league':'results')
  const orders = simulationPage === 'orders'
  const [state, setState] = useState<State | null>(null)
  const [symbol, setSymbol] = useState('BTCUSDT')
  const [watchlist, setWatchlist] = useState(savedWatchlist)
  const [filter, setFilter] = useState('')
  const [groupFilter, setGroupFilter] = useState('')
  const [history, setHistory] = useState<{ symbol: string; bars: Bar[] } | null>(null)
  const [connectionError, setConnectionError] = useState('')
  const [feedback, setFeedback] = useState<{ text: string; error: boolean; side?: string } | null>(null)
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
    const stream = new EventSource('/api/stream')
    stream.addEventListener('state', event => {
      requestGeneration.current += 1
      setState(JSON.parse((event as MessageEvent<string>).data) as State)
      setConnectionError('')
    })
    stream.onerror = () => {
      requestGeneration.current += 1
      setConnectionError('Live connection interrupted. Reconnecting…')
    }
    return () => stream.close()
  }, [])

  const deskAssets=state?[...state.assets,...(state.research_assets??[])]:[]
  const selected = deskAssets.find(asset => asset.symbol === symbol)
  const candleTime = selected?.last_candle ?? selected?.signal?.time
  useEffect(() => {
    if (tab !== 'Markets' || !orders) return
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
  }, [symbol, tab, candleTime, orders])

  async function mutate(path: string, method: string, body: object, message: string, side?: string) {
    setBusy(true)
    setFeedback(null)
    try {
      await api(path, { method, body: JSON.stringify(body) })
      await refresh()
      setFeedback({ text: message, error: false, side })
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
  const groups = [...new Set(state?.assets.map(asset => asset.category))]
  const visibleAssets = state?.assets.filter(asset =>
    (!watchlist || watchlist.includes(asset.symbol)) && (!groupFilter || asset.category === groupFilter) &&
    (`${asset.symbol} ${t(asset.label)}`).toLocaleLowerCase().includes(filter.trim().toLocaleLowerCase())
  ) ?? []
  function toggleWatch(symbol: string) {
    const current = watchlist ?? state?.assets.map(asset => asset.symbol) ?? []
    const next = current.includes(symbol) ? current.filter(item => item !== symbol) : [...current, symbol]
    setWatchlist(next)
    try { localStorage.setItem('paper-desk-watchlist', JSON.stringify(next)) } catch { /* The tab still retains the selection. */ }
  }
  return <div className="app pro">
    <aside className="sidebar">
      <div className="brand"><div className="brand-icon"><Activity size={24} /></div><div><strong>Paper Desk</strong><span>{t('Local trading terminal')}</span></div></div>
      <nav aria-label={t('Workspace')} className="navigation">
        {tabs.map(({ label, Icon },i) => <button key={label} aria-current={tab === label ? 'page' : undefined}
          onClick={() => { if(selected?.research_only&&label!=='Live Desk')setSymbol('BTCUSDT'); setTab(label); setSimulationPage('results'); setPlot(undefined); setFeedback(null) }}
          className={(tab === label ? 'active ' : '') + (i>2 ? 'aux-tab' : '')}><Icon size={16} /><span>{t(label === 'Markets' ? 'Simulation' : label)}</span></button>)}
      </nav>
      <div className="sidebar-footer"><span className="status-dot" />{t('Local simulation')}</div>
    </aside>
    <main className="workspace">
      <header className="workspace-header">
        {tab === 'Live Desk' ? <div className="desk-ticker">
          <h1 className="sr-only">{t(tab)}</h1>
          {deskAssets.filter(a => a.provider === 'Binance').map(a =>
            <button key={a.symbol} onClick={() => setSymbol(a.symbol)} aria-pressed={a.symbol === symbol}>
              {a.symbol.replace('USDT','')} <b>{connectionError ? '—' : format(a.price,priceDigits(a.symbol))}</b></button>)}
          <span title={t('Unavailable')}>XAU/USD — · DXY —</span>
          {state && !connectionError && <>
            <span className="tag">{t(selected?.signal?.regime ?? 'UNKNOWN')}</span>
            <span className="tag">CB · {t(state.halted || state.accounts.some(a=>a.risk_halted) ? 'HALTED' : 'Clear')}</span>
            <span className="tag">{t(selected?.market_session ?? 'UNKNOWN')}</span>
          </>}
        </div> : <div><h1>{t(tab === 'Markets' ? 'Simulation' : tab)}</h1><p>{t(active.description)}</p></div>}
        <div className="header-actions">
          <div className="segmented language-switch" role="group" aria-label={t('Language')}>
            <button type="button" lang="th" className={language === 'th' ? 'selected' : ''} aria-pressed={language === 'th'} onClick={() => setLanguage('th')}>ไทย</button>
            <button type="button" lang="en" className={language === 'en' ? 'selected' : ''} aria-pressed={language === 'en'} onClick={() => setLanguage('en')}>English</button>
          </div>
          <span className="tag">{t('Paper trading only')}</span>
          <span className={`tag ${liveCount && !connectionError ? 'tag-live' : ''}`}>{connectionError ? t('Backend offline') : t('{count} live feeds', { count: format(liveCount, 0) })}</span>
          <button className="button emergency" disabled={!state || busy || !!connectionError}
            onClick={() => state && void mutate('/halt', 'POST', { halted: !state.halted }, state.halted ? 'Emergency stop released' : 'Emergency stop is active.')}>
            <CircleStop size={17} />{t(state?.halted ? 'Release emergency stop' : 'Emergency stop')}
          </button>
        </div>
      </header>
      {connectionError && <p className="error" role="alert">{t(connectionError)}</p>}
      {tab === 'Shadow study' ? <ForwardStudy data={study} /> : studyWarning(study) &&
        <button className="error" onClick={() => setTab('Shadow study')}>{t('Shadow study')} · {t(studyWarning(study))}</button>}
      {feedback && <p className={feedback.error ? 'error' : 'success'} role={feedback.error ? 'alert' : 'status'}>
        {feedback.error ? error(feedback.text) : t(feedback.text, feedback.side ? { side: t(feedback.side) } : {})}
      </p>}
      {!state && !connectionError && <p className="panel empty" role="status">{t('Connecting to the local backend…')}</p>}
      {state && !connectionError && <>
        {tab === 'Live Desk' && selected && <Suspense fallback={<p>…</p>}><Terminal key={symbol} asset={selected} state={state}
          plotted={plot?.symbol===symbol ? plot : undefined} observations={observations??[]}
          select={setSymbol} simulate={() => { setSimulationPage('orders'); setTab('Markets') }} /></Suspense>}
        {tab === 'Markets' && <div className="segmented flex-wrap">
          <button className={simulationPage==='results'?'selected':''} onClick={()=>setSimulationPage('results')}>{t('Simulation & analytics')}</button>
          <button className={simulationPage==='league'?'selected':''} onClick={()=>setSimulationPage('league')}>{t('Strategy leaderboard')}</button>
          <button className={simulationPage==='forward'?'selected':''} onClick={()=>setSimulationPage('forward')}>{t('Phase 15 · 90 days')}</button>
          <a className="px-3 py-2" href="http://127.0.0.1:8779/" rel="noreferrer">{t('Phase 16 · Six portfolios')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8791/?news34" rel="noreferrer">{t('Phase 34 · News')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8791/?scalp33" rel="noreferrer">Phase 33 · Scalping</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8791/?day32" rel="noreferrer">Phase 32 · Day Trading</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8791/?swing31" rel="noreferrer">Phase 31 · Swing Trading</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8798/" rel="noreferrer">{t('Phase 35 · Trading planner')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8793/" rel="noreferrer">{t('Phase 30 · Live paper lab')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8792/" rel="noreferrer">{t('Phase 29 · BTC exposure')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8791/" rel="noreferrer">{t('Phase 28 · Research center')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8790/" rel="noreferrer">{t('Phase 27 · Portfolio rotation')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8789/" rel="noreferrer">{t('Phase 26 · Robustness')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8788/" rel="noreferrer">{t('Phase 25 · Strategy tests')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8787/" rel="noreferrer">{t('Phase 24 · Market scanner')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8786/" rel="noreferrer">{t('Phase 23 · Adaptive allocation')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8785/" rel="noreferrer">{t('Phase 22 · Portfolio lab')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8784/" rel="noreferrer">{t('Phase 21 · Strategy comparison')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8783/" rel="noreferrer">{t('Phase 20 · Trading costs')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8782/" rel="noreferrer">{t('Phase 19 · Trade diagnostics')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8781/" rel="noreferrer">{t('Phase 18 · Strategy lab')}</a>
          <a className="px-3 py-2" href="http://127.0.0.1:8780/" rel="noreferrer">{t('Phase 17 · Model research')}</a>
          <button className={simulationPage==='audit'?'selected':''} onClick={()=>setSimulationPage('audit')}>{t('Loss analysis')}</button>
          <button className={simulationPage==='accuracy'?'selected':''} onClick={()=>setSimulationPage('accuracy')}>{t('Accuracy')}</button>
          <button className={orders?'selected':''} onClick={()=>setSimulationPage('orders')}>{t('Paper bot')}</button>
        </div>}
        {tab === 'Markets' && simulationPage==='accuracy' && <Suspense fallback={<p>…</p>}><Accuracy /></Suspense>}
        {tab === 'Markets' && simulationPage==='league' && <Suspense fallback={<p>…</p>}><League halted={state.halted}/></Suspense>}
        {tab === 'Markets' && simulationPage==='forward' && <Suspense fallback={<p>…</p>}><AllocationForward halted={state.halted}/></Suspense>}
        {tab === 'Markets' && simulationPage==='audit' && <Suspense fallback={<p>…</p>}><LossAudit halted={state.halted} /></Suspense>}
        {tab === 'Markets' && simulationPage==='results' && <Simulation state={state} rows={observations} plot={r=>{
          setPlot(r); setSymbol(r.symbol); setTab('Live Desk'); window.scrollTo(0,0)
        }}/>}
        {tab === 'Macro & Journal' && <Suspense fallback={<p>…</p>}><MacroDesk assets={state.assets} symbol={symbol} /></Suspense>}
        {((tab === 'Markets' && orders) || tab === 'Settings') && <section className="panel panel-pad bot-controls">
          <div><h2>{t('Paper bot')}</h2><p className="hint">{t(state.halted ? 'HALTED' : state.bot_mode ?? 'PAUSED')}</p></div>
          <div className="flex flex-wrap gap-2">
            <button className="button primary" disabled={busy || state.halted || state.bot_mode === 'RUNNING' || !liveCount}
              onClick={() => void mutate('/paper/bot/start', 'POST', {}, 'Paper bot started.')}>{t('Start')}</button>
            <button className="button outline" disabled={busy || state.halted || state.bot_mode !== 'RUNNING'}
              onClick={() => void mutate('/paper/bot/pause', 'POST', {}, 'New entries paused.')}>{t('Pause')}</button>
            <button className="button outline" disabled={busy || state.halted || state.bot_mode === 'STOPPED'}
              onClick={() => void mutate('/paper/bot/stop', 'POST', {}, 'Paper bot stopped.')}>{t('Stop')}</button>
          </div>
        </section>}
        {((tab === 'Markets' && orders) || tab === 'Portfolio') && <AccountCards state={state} />}
        {tab === 'Markets' && orders && selected && <>
          <div className="market-grid">
            <section className="panel watchlist">
              <div className="panel-heading"><h2>{t('Watchlist')}</h2></div>
              <div className="panel-pad grid gap-2">
                <label className="field">{t('Asset class')}
                  <select value={groupFilter} onChange={event => setGroupFilter(event.target.value)}>
                    <option value="">{t('All markets')}</option>
                    {groups.map(group => <option key={group} value={group}>{t(group)}</option>)}
                  </select>
                </label>
                <label className="field">{t('Find a symbol')}
                  <input type="search" value={filter} onChange={event => setFilter(event.target.value)} />
                </label>
                {filter && <button className="button outline" onClick={() => setFilter('')}>{t('Clear search')}</button>}
              </div>
              {!visibleAssets.length && <p className="empty">{t('No matching watchlist assets.')}</p>}
              {[...new Set(visibleAssets.map(asset => asset.category))].map(group => <div key={group} className="watch-group">
                <h3>{t(group)}</h3>
                {visibleAssets.filter(asset => asset.category === group).map(asset => <button
                  key={asset.symbol} onClick={() => { setSymbol(asset.symbol); setFeedback(null) }}
                  className={`watch-row ${asset.symbol === symbol ? 'selected' : ''}`} aria-pressed={asset.symbol === symbol}>
                  <span><strong>{asset.symbol}</strong><small>{t(asset.label)}</small></span>
                  <span className="watch-value"><strong>{format(asset.price)}</strong>
                    <small className={asset.price !== null ? 'positive' : ''}>{t(asset.price !== null ? 'Live' : 'Unavailable')}</small></span>
                </button>)}
              </div>)}
            </section>
            <div className="grid min-w-0 gap-3.5">
                {selected.trade_plan != null && <TradePlan key={symbol} asset={selected} offline={!!connectionError}
                  mode={state.bot_mode} auto={state.settings.auto_trade} halted={state.halted} />}
              <section className="panel chart-panel">
                <div className="chart-header">
                  <div><h2>{selected.symbol}</h2><p className="hint">{t(selected.label)} · {selected.provider ?? t('No provider')}</p></div>
                  <div className="chart-price"><strong>{format(selected.price)} {selected.price !== null && selected.currency}</strong>
                    <p className="hint" title={selected.time ? timestamp(selected.time) : undefined}>{status(selected.status)}</p></div>
                </div>
                <div className="chart-caption"><span>{t('Closed 1-minute candles · UTC')}</span><span>{t('Volume')}</span></div>
                <dl className="chart-caption feed-details">
                  <div><dt>{t('Feed status')}</dt><dd>{t(selected.feed_state)}</dd></div>
                  <div><dt>{t('Market session')}</dt><dd>{t(selected.market_session)}</dd></div>
                  <div><dt>{t('Data access')}</dt><dd>{t(selected.entitlement)}</dd></div>
                  <div><dt>{t('Quote age')}</dt><dd>{selected.data_age_ms == null ? '—' : `${format(selected.data_age_ms / 1000, 1)} s`}</dd></div>
                  <div><dt>{t('Last updated')}</dt><dd>{selected.time == null ? '—' : timestamp(selected.time)}</dd></div>
                  <div><dt>{t('Bid / ask')}</dt><dd>{format(selected.quote?.bid)} / {format(selected.quote?.ask)}</dd></div>
                </dl>
                <MarketChart symbol={symbol} mark={selected.price} bars={history?.symbol === symbol ? history.bars : []} />
                <div className="chart-footer hint"><span>{t('Live line shows the current bid')}</span><a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">TradingView Lightweight Charts™ © 2025 TradingView, Inc.</a></div>
              </section>
            </div>
            <Orders key={symbol} asset={selected} state={state} busy={busy}
              submit={(side, kind, limit_price) => void mutate('/paper/orders', 'POST',
                { symbol, side, kind, limit_price, request_key: crypto.randomUUID() }, '{side} paper order accepted.', side)}
              cancel={id => void mutate(`/paper/orders/${id}/cancel`, 'POST', {}, 'Paper order cancelled.')} />
          </div>
          <Positions state={state} />
        </>}
        {tab === 'Portfolio' && <><PortfolioEquity state={state} /><Positions state={state} /><OrderHistory state={state} /><Fills state={state} />
          {!!state.events?.length && <section className="panel">
            <div className="panel-heading"><h2>{t('Risk and bot events')}</h2></div>
            <ul className="panel-pad grid gap-2">{state.events.map(event => <li key={event.id} className="hint">
              <time dateTime={new Date(event.time).toISOString()}>{timestamp(event.time)}</time> · {event.symbol && `${event.symbol} · `}{t(event.message)}
            </li>)}</ul>
          </section>}
        </>}
        {tab === 'Research' && <Suspense fallback={<p>…</p>}><ResearchPage assets={state.assets} initial={symbol} /></Suspense>}
        {tab === 'Settings' && <>
          <Suspense fallback={<p>…</p>}><SettingsPage settings={state.settings} busy={busy}
            save={(next: Settings) => mutate('/settings', 'PUT', next, 'Settings saved locally.')} /></Suspense>
          <section className="panel panel-pad">
            <h2>{t('Watchlist assets')}</h2>
            <div className="form-grid mt-3">{state.assets.map(asset => <label key={asset.symbol} className="check-field">
              <input type="checkbox" checked={!watchlist || watchlist.includes(asset.symbol)} onChange={() => toggleWatch(asset.symbol)} />
              {asset.symbol} · {t(asset.label)}
            </label>)}</div>
          </section>
        </>}
      </>}
    </main>
  </div>
}

createRoot(document.getElementById('root')!).render(<LocaleProvider>
  {!offline113&&!offline112&&!offline111&&!offline110&&!offline109&&!offline108&&window.parent===window&&location.search!=='?hub36'&&<ReturnHome/>}
  <Suspense fallback={<p>…</p>}>{offline113?<Offline113/>:offline112?<Offline112/>:offline111?<Offline111/>:offline110?<Offline110/>:offline109?<Offline109/>:offline108?<Offline108/>:location.port==='8799'?<Phase98/>:location.port==='8798'&&location.search==='?phase97'?<Phase97/>:location.port==='8798'&&location.search==='?phase96'?<Phase96/>:location.port==='8798'&&location.search==='?phase95'?<Phase95/>:location.port==='8798'&&location.search==='?phase94'?<Phase94/>:location.port==='8798'&&location.search==='?phase93'?<Phase93/>:location.port==='8798'&&location.search==='?phase92'?<Planner35 daily/>:location.port==='8798'&&location.search==='?phase91'?<Phase91/>:location.port==='8798'&&location.search==='?phase90'?<Phase90/>:location.port==='8798'&&location.search==='?phase89'?<Phase89/>:location.port==='8798'&&location.search==='?phase88'?<Phase88/>:location.port==='8798'&&location.search==='?phase87'?<Phase87/>:location.port==='8798'&&location.search==='?phase86'?<Phase86/>:location.port==='8798'&&location.search==='?phase85'?<Phase85/>:location.port==='8798'&&location.search==='?phase84'?<Phase84/>:location.port==='8798'&&location.search==='?phase83'?<Phase83/>:location.port==='8798'&&location.search==='?phase82'?<Phase82/>:location.port==='8798'&&location.search==='?phase81'?<Phase81/>:location.port==='8798'&&location.search==='?phase80'?<Phase80/>:location.port==='8798'&&location.search==='?phase79'?<Phase79/>:location.port==='8798'&&location.search==='?phase78'?<Phase78/>:location.port==='8798'&&location.search==='?phase77'?<Phase77/>:location.port==='8798'&&location.search==='?phase76'?<Phase75 repeat/>:location.port==='8798'&&location.search==='?phase75'?<Phase75/>:location.port==='8798'&&location.search==='?phase74'?<Phase74/>:location.port==='8798'&&location.search==='?phase73'?<Phase73/>:location.port==='8798'&&location.search==='?phase72'?<Phase72/>:location.port==='8798'&&location.search==='?phase71'?<Phase71/>:location.port==='8798'&&location.search==='?phase70'?<Phase70/>:location.port==='8798'&&location.search==='?phase69'?<Phase69/>:location.port==='8798'?<Planner35 overview={['?phase67','?phase68'].includes(location.search)}/>:location.port==='8793'?<Lab30/>:location.port==='8792'?<Lab29/>:location.port==='8791'?(location.search==='?hub36'?<Hub36/>:location.search==='?phase66'?<Phase65 risk/>:location.search==='?phase65'?<Phase65/>:location.search==='?phase64'?<Phase64/>:location.search==='?phase63'?<Phase63/>:location.search==='?phase62'?<Phase62/>:location.search==='?phase60'?<Phase60/>:location.search==='?phase59'?<Phase59/>:location.search==='?phase58'?<Phase58/>:location.search==='?phase57'?<Phase57/>:location.search==='?phase56'?<Phase56/>:location.search==='?phase55'?<Phase55/>:location.search==='?phase54'?<Phase54/>:location.search==='?phase53'?<Phase53/>:location.search==='?phase52'?<Phase52/>:location.search==='?phase51'?<Phase51/>:location.search==='?phase50'?<Phase50/>:location.search==='?phase49'?<Phase49/>:location.search==='?phase48'?<Phase48/>:location.search==='?phase47'?<Phase47/>:location.search==='?phase46'?<Phase46/>:location.search==='?intel45'?<Intel45/>:location.search==='?audit44'?<Audit44/>:location.search==='?regimes43'?<Regimes43/>:location.search==='?validation42'?<Validation42/>:location.search==='?rotation41'?<Rotation41/>:location.search==='?exits40'?<Exits40/>:location.search==='?allocation39'?<Allocation39/>:location.search==='?arena38'?<Arena38/>:location.search==='?forward37'?<Forward37/>:location.search==='?news34'?<News34/>:location.search==='?scalp33'?<Scalp33/>:location.search==='?day32'?<Day32/>:location.search==='?swing31'?<Swing31/>:<Lab28/>):location.port==='8790'?<Lab27/>:location.port==='8789'?<Lab26/>:location.port==='8788'?<Lab25/>:location.port==='8787'?<Scanner24/>:location.port==='8786'?<Adaptive23/>:location.port==='8785'?<Portfolio22/>:location.port==='8784'?<Strategies21/>:location.port==='8783'?<CostLab/>:location.port==='8782'?<Research19/>:location.port==='8781'?<EdgeStudy/>:location.port==='8780'?<MetaStudy/>:location.port==='8779'?<Horizons/>:<App />}</Suspense>
</LocaleProvider>)
