import {Phase108} from './Phase108'
import {Phase107} from './Phase107'
import {Phase105} from './Phase105'
import {Phase104} from './Phase104'
import {Breakout103,dailyGate} from './Phase103'
import {priceDigits} from './priceDigits'
import {assess,type Research} from './research99'
import {ResearchStrip} from './ResearchStrip'
import {useLab,Ranking,CardResults} from './Performance100'
import {use101,Table101,Result101} from './Phase101'
import { useEffect, useState } from 'react'
import { Bookmark, ChartCandlestick, NotebookPen } from 'lucide-react'
import { api } from './api'
import { useLocale } from './locale'
import type { ScanFrame, Setup } from './scan'
import { period } from './scan'
import type { Bar } from './api'
import { confirms } from './evidence61'
import type { Observation } from './Simulation'

type Props = {
  extended:ReturnType<typeof use101>
  extra?:boolean
  data?:Research; action?:string; now:number
  confirmation: Bar[]
  observations: Observation[]
  symbol: string; plans: Setup[]; frame: ScanFrame; change: (frame: ScanFrame) => void
  selected: string; show: (id: string) => void; seconds: number
}
const storage = 'paper-desk-watch-queue-v1'
function readQueue(): Record<string, number> {
  try {
    const parsed = JSON.parse(localStorage.getItem(storage) ?? '{}')
    return Object.fromEntries(Object.entries(parsed).filter(([, value]) =>
      typeof value === 'number' && value > Date.now())) as Record<string, number>
  } catch { return {} }
}

export function SetupWatch({extended,symbol, plans, frame, change, selected, show, seconds, observations, confirmation,data,action,now,extra=false}: Props) {
  const {t,language} = useLocale()
  const lab=useLab()
  const [queue, setQueue] = useState(readQueue)
  const [watching, watch] = useState(false)
  const [side, filter] = useState('All')
  const [memoryOnly, warn] = useState(false)
  const relevant = observations.filter(r=>r.frame===frame)
  const record = (p:Setup) => p.zone>2?undefined:relevant.find(r=>r.side===p.side && r.zone===p.zone && r.level===p.entry && r.created<p.expires && r.created>=p.expires-period[p.frame])
  const tracked = plans.filter(p => !p.invalid && (queue[p.id] || ['READY','OPEN','EXIT'].includes(record(p)?.status??'')))
  const list = (watching ? tracked : plans).slice().sort((a,b)=>{
    const priority=(p:Setup)=>p.invalid?3:p.side==='SELL'?2:assess(p,data,now).match?0:1
    return priority(a)-priority(b)
  })
  const visible = (s: string) => list.filter(p => s === 'All' || s === p.side)
  function toggle(p: Setup) {
    const next = {...readQueue(), ...queue}
    if (next[p.id]) delete next[p.id]
    else next[p.id] = p.expires
    setQueue(next)
    try { localStorage.setItem(storage, JSON.stringify(next)) } catch { warn(true) }
  }
  return <section id="trade-plans" tabIndex={-1} aria-labelledby="plans-heading" className="scanner">
    <div className="desk-row">
      <h2 id="plans-heading">99 · {t('Master orders')} · {symbol}</h2>
      <small>{relevant.filter(r=>['OPEN','EXIT'].includes(r.status)).length} {t('OPEN')} · {relevant.filter(r=>['WAIT','READY'].includes(r.status)).length} {t('PENDING')}</small>
      <button aria-pressed={!watching} onClick={() => {watch(false); filter('All')}}>{t('Live scan')} ({plans.length})</button>
      <button aria-pressed={watching} onClick={() => {watch(true); filter('All')}}>{t('Watch queue')} ({tracked.length})</button>
      <span className="hint">{t('Next close')} · {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2,'0')}</span>
      <div className="desk-tools">
        {(Object.keys(period) as ScanFrame[]).map(f => <button key={f} className="period" aria-pressed={frame === f}
          onClick={() => {change(f); filter('All'); watch(false)}}>{f}</button>)}
        {['All','BUY','SELL'].map(s => <button key={s} aria-pressed={side === s} onClick={() => filter(s)}>{t(s)} ({visible(s).length})</button>)}
      </div>
    </div>
    <p className="hint">{t('Scenarios only. No orders. Scores are points, not probabilities. SELL models downside only.')}</p>
    {!extra&&<><ResearchStrip data={data} action={action} now={now}/><Ranking data={lab}/></>}
    <Phase108/>
    <Phase107 symbol={symbol}/>
    <Phase105 data={extended?.phase105} symbol={symbol}/>
    <Phase104 data={extended?.phase104} symbol={symbol}/>
    <Breakout103 data={extended?.phase103} symbol={symbol} now={now}/>
    <Table101 data={extended} symbol={symbol}/>
    <p className="hint">{extra?(language==='th'?'เหรียญวิจัย · ติดตามแผนจำลองแยกจากพอร์ตหลัก · ไม่มีข้อมูล Phase 92–98 สำหรับเหรียญนี้':'Research only · Independent paper observations · No Phase 92–98 evidence for this coin'):
      language==='th'?'เรียงตามภาวะ BTC · คะแนนวัดเงื่อนไขเทคนิคเท่านั้น · จำนวนซื้อเป็นตัวอย่างแยกแต่ละแผน · SELL ไม่เปิด Short':'BTC regime alignment first · Technical points only · Alternative sizes, no short selling.'}</p>
    {memoryOnly && <p role="alert">{t('Queue saved in memory only')}</p>}
    {!plans.length ? <p className="panel panel-pad">{t('Waiting for fresh Binance quotes, account data and 60 closed bars.')}</p> :
      !visible(side).length ? <p className="panel panel-pad">{t('No matching setups. Pin a card in Live scan until the next close.')}</p> :
      <div className="scan-grid">{visible(side).map(p => <Card key={p.id} p={p} symbol={symbol} pinned={!!queue[p.id]} observation={record(p)}
        lab={lab} extended={extended} extra={extra} analysis={assess(p,data,now,action)}
        engulfed={confirms(p,confirmation,Date.now(),period[frame])}
        toggle={() => toggle(p)} active={selected === p.id} chart={() => show(selected === p.id ? '' : p.id)} />)}</div>}
  </section>
}

function Card({p, symbol, pinned, toggle, active, chart, observation,analysis,engulfed,lab,extended,extra}: {
  extra:boolean; extended:ReturnType<typeof use101>
  lab:ReturnType<typeof useLab>
  analysis:ReturnType<typeof assess>; engulfed:boolean
  observation?: Observation
  p: Setup; symbol: string; pinned: boolean; toggle: () => void; active: boolean; chart: () => void
}) {
  const {t,format:fmt,timestamp,language} = useLocale()
  const format=(value:number|null|undefined,digits=priceDigits(symbol))=>fmt(value,digits)
  const tr=(th:string,en:string)=>language==='th'?th:en
  const [saved, save] = useState('')
  const buy = p.side === 'BUY'
  const daily=p.kind==='BREAKOUT'&&p.frame==='1d'
  const paused=daily&&!dailyGate(extended?.phase103,symbol,Date.now())?.allowed
  const status = p.invalid ? 'Outside stop' : !paused && p.confirmed ? 'Technical checks passed' : 'Waiting for confirmation'
  const metrics = [
    [t('Entry'), format(p.entry), 'gold'], ['SL',format(p.stop),'negative'], [t('Risk per unit'),format(p.risk),''],
    ['TP1 · 1R',format(p.tp1),'positive'], ['TP2 · 2R',format(p.tp2),'positive'], [t('Distance'),format(p.distance),''],
    ['TP3 · 3R',format(p.tp3),'positive'],[t('Estimated net TP2'),format(p.quantity && p.quantity*(2*p.risk-p.costs)),''],[t('Trail after TP1'),format(buy?p.tp1-p.risk:null),''],
    [t('Quantity'),format(p.quantity, 8),''], [t('Estimated loss'),p.loss == null ? '—' : format(p.loss) + ' (' + format(p.loss / p.equity * 100) + '%)',''],
    [t('Net reward / risk'),format(p.ratio),''],
  ]
  async function journal() {
    save('…')
    const note = [symbol, p.kind + ' · ' + p.frame, paused?tr('103 · พักแผน','103 · Paused'):t(status), t('Setup points') + ' ' + p.score + '/100',
      ...analysis.reasons.map(reason=>t(reason)),...p.checks.map(c => (c.pass ? '✓ ' : '× ') + t(c.key)),
      ...metrics.map(([label,value]) => label + ' ' + value), 'ATR ' + format(p.atr), 'RSI ' + format(p.rsi),
      t('Expires') + ' ' + timestamp(p.expires), t('Scenario only')].join(' · ')
    try {
      await api('/journal', {method:'POST',body: JSON.stringify({symbol,note})})
      save('Note saved')
    } catch { save('Journal unavailable') }
  }
  return <article className="panel scan-card">
    <header><strong>{p.kind}</strong><b className={buy ? 'positive':'negative'}>{t(p.side)}</b>
      <span>{p.frame}</span><span className="ms-auto">{t('Setup points')} <b>{p.score}/100</b></span></header>
    <div className={p.invalid ? 'negative' : !paused && p.confirmed ? 'positive' : 'gold'}>
      {paused?tr('103 · พักแผน','103 · Paused'):t(status)} · {observation ? t(observation.status) : t('Live scan')} · USDT</div>
    <div className="hint">{buy&&<b className="gold">{tr('เฝ้าดู','Watch')} · </b>}{!paused&&analysis.match&&<span className="sky">{tr('เข้ากับภาวะตลาด','Regime aligned')} · </span>}
      {analysis.reasons.length?<span className="gold">{t(analysis.reasons[0])} {analysis.reasons.length>1?'+'+(analysis.reasons.length-1):''}</span>:
      tr('เฝ้าดูเท่านั้น','Watch only')} · {engulfed?tr('แท่งยืนยันแล้ว','Candle confirmed'):tr('รอแท่งยืนยัน','Await candle')}</div>
    <dl>{metrics.map(([label,value,color]) => <div key={label}><dt>{label}</dt><dd className={color}>{value}</dd></div>)}</dl>
    {buy && <p className="hint">{t('Position value')} · {format(p.quantity && p.entry * p.quantity)} USDT</p>}
    <Result101 data={extended} symbol={symbol} id={p.frame+'/'+p.kind} extra={extra}/>
    {!extra&&<CardResults data={lab} id={[symbol,p.frame,p.kind].join('/')}/>}
    <footer>
      <button aria-pressed={pinned} disabled={p.invalid && !pinned} onClick={toggle}><Bookmark size={14}/>{t(pinned ? 'Unpin' : 'Pin')}</button>
      <button aria-pressed={active} onClick={chart}><ChartCandlestick size={15}/>{t('Chart')}</button>
      <button disabled={saved === '…' || saved === 'Note saved'} onClick={journal}><NotebookPen size={14}/>{t(saved || 'Journal')}</button>
    </footer>
    <details><summary>{t('Show reasoning')}</summary>
      <p>{t(p.frame==='5m'?'Wait for a closed 1m engulfing candle in the zone.':'Wait for a closed 5m engulfing candle in the zone.')} {observation && t(observation.reason)}</p>
      {analysis.reasons.map(reason=><p key={reason}>• {t(reason)}</p>)}
      <p>{p.zone<=2?t('Range of 15 closed bars. Zone 2 uses the extreme. Zone 1 shifts inward by half ATR. Stop distance is one ATR.'):t(p.kind)}</p>
      {buy&&<p>{tr('หลัง TP1 จำลองเลื่อน SL ตามจุดสูงสุดห่าง 1 ATR ไม่มีการส่งคำสั่ง','After TP1, illustrative stop trails the high by 1 ATR. No orders.')}</p>}
      <p>ATR {format(p.atr)} · RSI {format(p.rsi)} · {buy ? 'Ask' : 'Bid'} {format(p.price)}</p>
      {p.checks.map(c => <div key={c.key}><span className={c.pass ? 'positive' : 'negative'}>{c.pass ? '✓' : '×'} </span>
        {t(c.key)} · {c.pass ? c.weight : 0}/{c.weight}</div>)}
      <p>{t('Estimated round trip per unit')} · {format(p.costs,4)} USDT</p>
      <p>{t('Size is an estimate. Portfolio limits and execution prices can change.')}</p>
      <p>{t('Expires')} · {timestamp(p.expires)}</p>
    </details>
  </article>
}

export function FedNews() {
  const {t,timestamp} = useLocale()
  const [items,setItems] = useState<{title: string; url: string; published: number}[]>()
  useEffect(() => {
    const controller = new AbortController()
    const read = () => api<NonNullable<typeof items>>('/fed-news',{signal: controller.signal})
      .then(setItems).catch(() => setItems([]))
    void read()
    const timer = window.setInterval(read,3600000)
    return () => {controller.abort(); window.clearInterval(timer)}
  },[])
  return <section className="panel panel-pad grid gap-2">
    <h2>{t('Federal Reserve · Monetary policy')}</h2>
    <p className="hint">{t('Official releases, checked hourly. News does not affect scores or orders.')}</p>
    {!items ? '…' : !items.length ? t('Unavailable') : items.map(item =>
      <div key={item.url} className="hint">{timestamp(item.published)} · <a href={item.url} target="_blank" rel="noreferrer">{item.title}</a></div>)}
  </section>
}
