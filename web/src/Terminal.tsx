import { useEffect, useMemo, useState } from 'react'
import { Maximize, RefreshCw } from 'lucide-react'
import { api, type Asset, type Bar, type State } from './api'
import { analyse, closedBars, frames, efficiency, patterns, structure, type Frame } from './technical'
import type { Observation } from './Simulation'
import { MarketChart } from './MarketChart'
import { TradePlan } from './TradePlan'
import { SetupWatch } from './SetupWatch'
import { scan, period, type ScanFrame } from './scan'
import { useLocale } from './locale'

type Readings = Record<Frame, ReturnType<typeof analyse>>

function Liquidity({asset, now}: {asset:Asset;now:number}) {
  const {t,format,timestamp} = useLocale()
  const depth = asset.feed_state==='REALTIME' && asset.quote && now >= asset.quote.received_at &&
    asset.liquidity && now <= asset.liquidity.valid_until ? asset.liquidity : null
  const flow = depth?.flow && now >= depth.flow.minute + 60000 && now < depth.flow.minute + 120000 ? depth.flow : null
  const context=asset.context
  const fresh=(sample?:{at:number;value:number}|null)=>
    sample && now-sample.at>=-1000 && now-sample.at<=90000 ? sample : null
  const funding=fresh(context?.funding), oi=fresh(context?.interest)
  function pressure(label:string, buy:number, sell:number, value:number, unit:string) {
    const share = buy+sell ? 100*buy/(buy+sell) : null
    return <div className="grid gap-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <strong>{t(label)}</strong>
        <b className={value>0?'positive':value<0?'negative':''}>{value>0?'+':''}{format(value)} {unit}</b>
      </div>
      {share!=null && <div className="h-1.5 rounded-sm overflow-hidden bg-[#fc6579]" aria-hidden="true">
        <div className="h-full bg-[#1cc99c]" style={{width:share+'%'}} />
      </div>}
      <div className="flex flex-wrap justify-between gap-1 text-xs tabular-nums">
        <span className="positive">{t('BUY')} {format(buy)}</span>
        <span className="negative">{t('SELL')} {format(sell)}</span>
      </div>
    </div>
  }
  return <section className="panel">
    <div className="desk-row">
      <h2>{t('Liquidity and order flow')}</h2><span className="tag">{asset.symbol} · USDT</span>
      {depth && <span className="hint">{t('Spread (bps)')} · {format(depth.spread_bps,4)}</span>}
      <span className="hint ms-auto">{t('Observation only')}</span>
    </div>
    {!depth ? <p className="hint panel-pad">{t('Unavailable')}</p> :
      <div className="panel-pad grid gap-6 md:grid-cols-2">
        <div className="grid gap-2 content-start">
          {pressure('Book imbalance · 10 levels per side',depth.bid_depth,depth.ask_depth,depth.imbalance,'%')}
          <p className="hint">{t('Resting orders can be cancelled. This is not a win probability.')}</p>
        </div>
        <div className="grid gap-2 content-start">
          {flow ? <>
            {pressure('Volume delta · 1m',flow.buy,flow.sell,flow.delta,'USDT')}
            <p className="hint">{t('Taker buys minus sells. Minute closed at')} {timestamp(flow.minute+60000)}</p>
            <p className={(flow.z??0)>=3?'gold':'hint'}>
              {flow.z==null ? (flow.prior<30 ? t('Building flow history')+' · '+flow.prior+'/30' : t('Unavailable')) :
                t(flow.z>=3 ? (flow.delta>0?'Unusual buying':'Unusual selling') : 'Absolute delta vs prior 30m')+' · '+format(flow.z)+' σ'}
            </p>
          </> : <p className="hint">{t('Waiting for a closed 1m volume update')}</p>}
        </div>
      </div>}
    <div className="panel-pad grid gap-4 sm:grid-cols-3 border-t border-slate-800">
      <div><p className="hint">{t('Futures funding rate')}</p>
        <b>{funding?format(funding.value*100,6)+'%':t('Unavailable')}</b>
        {funding && <p className="hint">{timestamp(funding.at)}</p>}</div>
      <div><p className="hint">{t('Open interest')}</p>
        <b>{oi?format(oi.value,3)+' '+asset.symbol.replace(/USDT$/,''):t('Unavailable')}</b>
        {oi && <p className="hint">{timestamp(oi.at)}</p>}</div>
      <div><p className="hint">{t('Fed event watch')}</p>
        <b className={context?.release||context?.risk==='Meeting today or tomorrow'?'gold':''}>{t(context?.risk??'Unavailable')}</b>
        {context?.meeting && <p className="hint">FOMC · {context.meeting.join(' – ')} ET</p>}
        {context?.release && <a className="sky" href={context.release.url} target="_blank" rel="noreferrer">{context.release.title}</a>}</div>
    </div>
  </section>
}

export function Terminal({ asset, state, select, simulate, plotted, observations }: {
  plotted?: Observation; observations: Observation[]
  asset: Asset; state: State; select: (symbol: string) => void; simulate: () => void
}) {
  const { t, format, timestamp } = useLocale()
  const [frame, setFrame] = useState<Frame>(plotted?.frame==='15m'?'15m':'1h')
  const [layer,setLayer]=useState(plotted?'Sim orders':'Setup watch')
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
  const [history, setHistory] = useState<{symbol: string; values: Readings; minutes: Bar[]}>()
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
      setHistory({symbol, values, minutes:data[0].filter(b=>b.time+60000<=now)})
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
  const best = active ?? plans.filter(p=>!p.invalid).sort((a,b)=>b.score-a.score||a.distance-b.distance)[0]
  const match = observations.filter(r=>r.symbol===symbol)
  const candidate = best && match.find(r=>r.frame===scanFrame && r.side===best.side && r.zone===best.zone &&
    r.level===best.entry && r.created>=best.expires-period[scanFrame] && r.created<best.expires)
  const ready = best && !best.invalid && candidate && ['READY','OPEN'].includes(candidate.status)
  const similar = best ? match.filter(r=>r.status==='CLOSED' && r.frame===scanFrame && r.side===best.side && r.zone===best.zone) : []
  const logged = plotted ?? match.find(r=>r.entry!=null)
  const info = useMemo(()=>patterns(row?.bars??[]),[row])
  const hour=values?.['1h'], day=values?.['1d'].bars.at(-1)
  const er=efficiency(hour?.bars??[])
  const adx=asset.signal?.indicators?.adx
  const regime=er==null || adx==null ? 'Unavailable' : adx>=25 && er>=.3 ? 'Trend' : er<.15 ? 'Tight range':'Wide range'
  const validDay=day && day.time===Math.floor(now/86400000)*86400000-86400000 ? day : undefined
  const range=hour?.bars.slice(-20)??[]
  const box=range.length===20 ? [Math.min(...range.map(b=>b.low)),Math.max(...range.map(b=>b.high))] : null
  const seconds = Math.ceil((period[scanFrame] - now % period[scanFrame]) / 1000)
  const last = row?.bars.at(-1)
  const lines = useMemo(() => {
    const output: {price:number;title:string;color:string}[]=[]
    function add(price:number,title:string,color='#ffc358') {
      if(price>0 && !output.some(l=>l.price===price)) output.push({price,title,color})
    }
    if (logged && ['Sim orders','Both'].includes(layer)) {
      const entry=logged.entry??logged.level, delta=logged.side==='BUY'?logged.risk:-logged.risk
      add(entry,'Sim'); add(entry-delta,'SL','#fc6579'); add(entry+delta,'1R','#1cc99c'); add(entry+2*delta,'2R','#1cc99c')
      if(logged.exit) add(logged.exit,t('Exit'),'#87baff')
    }
    if (best && (active || best.confirmed) && ['Setup watch','Both'].includes(layer)) {
      add(best.entry,t('Entry')); add(best.stop,'SL','#fc6579'); add(best.tp1,'TP1','#1cc99c'); add(best.tp2,'TP2','#1cc99c')
    }
    if (levels && row) for(const n of [10,20,50]){
      if(row.bars.length<n) continue
      add(Math.min(...row.bars.slice(-n).map(b=>b.low)),'S'+n,'#1cc99c')
      add(Math.max(...row.bars.slice(-n).map(b=>b.high)),'R'+n,'#fc6579')
    }
    return output
  }, [levels,row,t,active?.id,best?.id,best?.confirmed,layer,logged?.id,logged?.entry,logged?.exit])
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
          <button className="plans-jump" onClick={() => {
            const plans = document.getElementById('trade-plans')
            plans?.focus({preventScroll:true})
            plans?.scrollIntoView({block:'start'})
          }}>{t('Trading plans')} ↓</button>
          <button aria-pressed={volume} onClick={() => setVolume(!volume)}>{t('Volume')}</button>
          <button aria-pressed={rsi} onClick={() => setRsi(!rsi)}>RSI</button>
          {frames.map(f => <button key={f} className="period" aria-pressed={f === frame} onClick={() => setFrame(f)}>{f}</button>)}
        </div>
      </div>
      <div className="desk-row hint">
        <label>{t('Overlay')} <select value={layer} onChange={e=>setLayer(e.target.value)}>
          {['Setup watch','Sim orders','Both','None'].map(k=><option key={k} value={k}>{t(k)}</option>)}</select></label>
        <label><input type="checkbox" checked={levels} onChange={e=>setLevels(e.target.checked)} /> {t('Key levels')} (10/20/50)</label>
        {layer==='Sim orders' && <span>{logged ? '#' + logged.id + ' · ' + timestamp(logged.opened??logged.created) : t('No observations in this view')}</span>}
        {active && <button onClick={() => setOverlay('')}>{active.side} {active.frame} · {active.zone} ×</button>}
        <span>{t('Bid / ask')} · {format(asset.quote?.bid)} / {format(asset.quote?.ask)}</span>
        <span className="ms-auto">{t('Last closed bar opened')} · {last ? timestamp(last.time) : '—'}</span>
        <button onClick={() => refresh(n => n + 1)} aria-label={t('Refresh chart')}><RefreshCw size={14}/></button>
        <button onClick={() => setFit(n => n + 1)}><Maximize size={13}/> {t('Fit chart')}</button>
      </div>
      {row ? <MarketChart symbol={symbol + ' · ' + frame} bars={row.bars} mark={asset.price}
        showVolume={volume} oscillator={rsi ? row.rsi : undefined} levels={lines} fit={fit} />
        : <p className="empty">{t('Reading candles…')}</p>}
      <div className="chart-footer hint"><span>{t(info.sweep)} · {info.gaps.length} FVG · {t(info.harmonic)} · UTC · {row?.bars.length ?? 0} {rsi && ' · RSI(14)'}</span>
        <a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">TradingView Lightweight Charts™ © 2025 TradingView, Inc.</a></div>
    </section>
    <SetupWatch key={symbol} symbol={symbol} frame={scanFrame} plans={plans} selected={overlay} seconds={seconds}
      confirmation={scanFrame==='5m'?history?.minutes??[]:values?.['5m'].bars??[]}
      observations={match} change={f => {setScanFrame(f); setOverlay('')}} show={id => {
        setOverlay(id); setLayer('Setup watch')
        if (id) {
          setFrame(scanFrame)
          document.querySelector('.terminal')?.scrollIntoView({block:'start'})
        }
      }} />
    {asset.trade_plan && <TradePlan key={symbol} asset={asset} offline={false} mode={state.bot_mode}
      auto={state.settings.auto_trade} halted={state.halted}
      trend={values?.['4h'].bars.at(-1)?.time===Math.floor(now/14400000)*14400000-14400000 ? values['4h'].trend : null} />}
    {asset.provider==='Binance' && <Liquidity asset={asset} now={now} />}
    <div className="desk-lower">
      <section className="panel">
        <div className="panel-heading"><h2>{t('Trend by timeframe')}</h2><span className="hint">EMA 20 / 50</span></div>
        <div className="table-scroll"><table><thead><tr><th>TF</th><th>{t('Direction')}</th><th>RSI</th><th>ATR</th><th>{t('Price action')}</th></tr></thead>
          <tbody>{[...frames].reverse().map(f => {
            const m = values?.[f]
            return <tr key={f} className={frame === f ? 'desk-active' : ''}><th><button onClick={() => setFrame(f)}>{f}</button></th>
              <td className={m?.trend === 'Bullish' ? 'positive' : m?.trend === 'Bearish' ? 'negative' : ''}>{m?.trend ? t(m.trend) : '—'}</td>
              <td>{format(m?.rsi.at(-1)?.value)}</td><td>{format(m?.atr)}</td><td>{t(structure(m?.bars??[]))}</td></tr>
          })}</tbody></table></div>
        <p className="hint p-3">{t('A dash means insufficient contiguous history. Chart intervals do not change the bot.')}</p>
      </section>
      <div className="grid content-start gap-3">
        <section className="panel panel-pad grid gap-2">
          <h2>{t('Setup watch')} · {ready?t(best.side):t('WAIT')} · {best?.score??'—'}/100</h2>
          {best && <div className="hint">{best.side} · {scanFrame} · {t('Entry')} {format(best.entry)} · {t(candidate?.status??'WAIT')}</div>}
          <dl className="setup-targets">{[
            ['SL',ready?best.stop:null],['TP1',ready?best.tp1:null],['TP2',ready?best.tp2:null],
            ['TP3 (3R)',ready?best.entry+(best.side==='BUY'?3:-3)*best.risk:null]
          ].map(([label,value])=><div key={String(label)}><dt>{label}</dt><dd>{format(typeof value==='number'?value:null)}</dd></div>)}</dl>
          <div>{t(regime)} · ADX {format(adx)} · ER {format(er)}</div>
          <div className="hint">{t('Active range')} · {box ? [box[0],(box[0]+box[1])/2,box[1]].map(v=>format(v)).join(' / ') : '—'}</div>
          <div className="hint">PDH {format(validDay?.high)} · Mid {format(validDay && (validDay.high+validDay.low)/2)} · PDL {format(validDay?.low)}</div>
          {asset.price!=null && validDay && <span className="hint">{t(asset.price>(validDay.high+validDay.low)/2?'Above previous midpoint':'At or below previous midpoint')}</span>}
          <details><summary>{t('Show reasoning')}</summary>
            <p>1h · {t(hour?.trend??'Unavailable')} / 4h · {t(values?.['4h'].trend??'Unavailable')}</p>
            {info.gaps.slice(-3).map((g,i)=><p key={i}>FVG {t(g.side)} · {format(g.low)} – {format(g.high)}</p>)}
            <p>{t(scanFrame==='5m'?'Wait for a closed 1m engulfing candle in the zone.':'Wait for a closed 5m engulfing candle in the zone.')}</p>
            <p>{t('Similar closed setups')} · {similar.filter(r=>r.pnl!>0).length} / {similar.length} {t('profitable')}</p>
            <p>{t('Levels use the planned entry. TP3 is for reference only.')}</p>
          </details>
        </section>
        <button className="button primary" onClick={simulate}>{t('Open simulation')} · {symbol}</button>
      </div>
    </div>
  </>
}
