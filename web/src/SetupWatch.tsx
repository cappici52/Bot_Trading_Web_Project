import { useEffect, useState } from 'react'
import { Bookmark, ChartCandlestick, NotebookPen } from 'lucide-react'
import { api } from './api'
import { useLocale } from './locale'
import type { ScanFrame, Setup } from './scan'
import { period } from './scan'
import type { Bar } from './api'
import { confirms, probability, type Report61, type Evidence } from './evidence61'
import type { Observation } from './Simulation'

type Props = {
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

export function SetupWatch({symbol, plans, frame, change, selected, show, seconds, observations, confirmation}: Props) {
  const {t,language} = useLocale()
  const [report,setReport]=useState<Report61>()
  useEffect(()=>{
    const c=new AbortController()
    fetch('/scanner61.json',{cache:'no-store',signal:c.signal}).then(r=>r.json()).then(data=>{
      if(data.version===2 && !c.signal.aborted)setReport(data)
    }).catch(()=>{})
    return ()=>c.abort()
  },[])
  const [queue, setQueue] = useState(readQueue)
  const [watching, watch] = useState(false)
  const [side, filter] = useState('All')
  const [memoryOnly, warn] = useState(false)
  const relevant = observations.filter(r=>r.frame===frame)
  const record = (p:Setup) => relevant.find(r=>r.side===p.side && r.zone===p.zone && r.level===p.entry && r.created<p.expires && r.created>=p.expires-period[p.frame])
  const tracked = plans.filter(p => !p.invalid && (queue[p.id] || ['READY','OPEN','EXIT'].includes(record(p)?.status??'')))
  const list = watching ? tracked : plans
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
      <h2 id="plans-heading">{t('Master orders')} · {symbol}</h2>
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
    <p className="hint">{language==='th'?'ML 61 · หลังแท่งยืนยันเท่านั้น · สถิติรวม BTC ETH SOL แยกฝั่งและกรอบเวลา เม.ย.–ก.ค. 2025 · ต้นทุนขาละ 0.15% · วัดผลสดอัตโนมัติเฉพาะ 15m และ 1h':'ML 61 · Conditional on confirmation · BTC ETH SOL pooled by side and interval, Apr–Jul 2025 · 0.15% per side · Automatic live observations only for 15m and 1h'}</p>
    <a className="hint underline" href="http://127.0.0.1:8791/?hub36#62" target="_blank" rel="noreferrer">
      {language==='th'?'Phase 62 · เทียบผลสดทั้ง 5 กรอบเวลากับกฎกลับสู่ค่าเฉลี่ย ↗':'Phase 62 · Compare all five live intervals with mean reversion ↗'}
    </a>
    {memoryOnly && <p role="alert">{t('Queue saved in memory only')}</p>}
    {!plans.length ? <p className="panel panel-pad">{t('Waiting for fresh Binance quotes, account data and 15 closed bars.')}</p> :
      !visible(side).length ? <p className="panel panel-pad">{t('No matching setups. Pin a card in Live scan until the next close.')}</p> :
      <div className="scan-grid">{visible(side).map(p => <Card key={p.id} p={p} symbol={symbol} pinned={!!queue[p.id]} observation={record(p)}
        evidence={['BTCUSDT','ETHUSDT','SOLUSDT'].includes(symbol)?report?.frames?.[frame]?.[p.side]:undefined}
        engulfed={confirms(p,confirmation,Date.now(),period[frame])}
        toggle={() => toggle(p)} active={selected === p.id} chart={() => show(selected === p.id ? '' : p.id)} />)}</div>}
  </section>
}

function Card({p, symbol, pinned, toggle, active, chart, observation,evidence,engulfed}: {
  evidence?:Evidence; engulfed:boolean
  observation?: Observation
  p: Setup; symbol: string; pinned: boolean; toggle: () => void; active: boolean; chart: () => void
}) {
  const {t,format,timestamp,language} = useLocale()
  const tr=(th:string,en:string)=>language==='th'?th:en
  const prob=probability(evidence,p.inputs)
  const avoid=p.invalid||p.risk<=p.costs||p.ratio<=1||!evidence?.qualified||prob===null||prob<.6
  const action=avoid?tr('หลีกเลี่ยง','Avoid'):p.confirmed&&engulfed&&
    (p.side==='SELL'||p.quantity!==null)?tr('ผ่านเกณฑ์จำลอง','Simulation eligible'):tr('รอยืนยัน','Wait')
  const [saved, save] = useState('')
  const buy = p.side === 'BUY'
  const status = p.invalid ? 'Outside stop' : p.confirmed ? 'Technical checks passed' : 'Waiting for confirmation'
  const metrics = [
    [t('Entry'), format(p.entry), 'gold'], ['SL',format(p.stop),'negative'], [t('Risk per unit'),format(p.risk),''],
    ['TP1 · 1R',format(p.tp1),'positive'], ['TP2 · 2R',format(p.tp2),'positive'], [t('Distance'),format(p.distance),''],
    [t('Quantity'),format(p.quantity, 8),''], [t('Estimated loss'),p.loss == null ? '—' : format(p.loss) + ' (' + format(p.loss / p.equity * 100) + '%)',''],
    [t('Net reward / risk'),format(p.ratio),''],
  ]
  async function journal() {
    save('…')
    const note = [symbol, p.side + ' ' + p.zone + ' · ' + p.frame, t(status), t('Setup points') + ' ' + p.score + '/100',
      ...p.checks.map(c => (c.pass ? '✓ ' : '× ') + t(c.key)),
      ...metrics.map(([label,value]) => label + ' ' + value), 'ATR ' + format(p.atr), 'RSI ' + format(p.rsi),
      t('Expires') + ' ' + timestamp(p.expires), t('Scenario only')].join(' · ')
    try {
      await api('/journal', {method:'POST',body: JSON.stringify({symbol,note})})
      save('Note saved')
    } catch { save('Journal unavailable') }
  }
  return <article className="panel scan-card">
    <header><strong>{p.side}_ZONE_{p.zone}</strong><b className={buy ? 'positive':'negative'}>{t(p.side)}</b>
      <span>{p.frame}</span><span className="ms-auto">{t('Setup points')} <b>{p.score}/100</b></span></header>
    <div className={p.invalid ? 'negative' : p.confirmed ? 'positive' : 'gold'}>
      {t(status)} · {observation ? t(observation.status) : t('Live scan')} · USDT</div>
    <div className="hint">ML 61 · <b className={avoid?'gold':'positive'}>{evidence?action:tr('ข้อมูลไม่พร้อม','Unavailable')}</b> · {tr('โอกาสกำไรหากยืนยัน','Win if confirmed')} {prob===null||p.invalid?'—':format(prob*100,1)+'%'}</div>
    {evidence&&<p className="hint">{tr('ชนะย้อนหลัง','Historical wins')} {evidence.wins}/{evidence.n} · {tr('สุทธิเฉลี่ยต่อครั้ง','Mean net')} {evidence.mean===null?'—':format(evidence.mean*100,3)+'%'}</p>}
    <dl>{metrics.map(([label,value,color]) => <div key={label}><dt>{label}</dt><dd className={color}>{value}</dd></div>)}</dl>
    {buy && <p className="hint">{t('Position value')} · {format(p.quantity && p.entry * p.quantity)} USDT</p>}
    <footer>
      <button aria-pressed={pinned} disabled={p.invalid && !pinned} onClick={toggle}><Bookmark size={14}/>{t(pinned ? 'Unpin' : 'Pin')}</button>
      <button aria-pressed={active} onClick={chart}><ChartCandlestick size={15}/>{t('Chart')}</button>
      <button disabled={saved === '…' || saved === 'Note saved'} onClick={journal}><NotebookPen size={14}/>{t(saved || 'Journal')}</button>
    </footer>
    <details><summary>{t('Show reasoning')}</summary>
      <p>{t(p.frame==='5m'?'Wait for a closed 1m engulfing candle in the zone.':'Wait for a closed 5m engulfing candle in the zone.')} {observation && t(observation.reason)}</p>
      {evidence&&<p>{tr('ฝึก / สอบเทียบ','Train / calibrate')} {evidence.train} / {evidence.cal} · {evidence.qualified?tr('ผ่านเกณฑ์วิจัย','Research gates passed'):tr('ยังไม่ผ่านเกณฑ์ผลตอบแทนและจำนวนตัวอย่างที่คะแนน ≥60%','Insufficient evidence at ≥60%')}. {prob===null&&tr('ซ่อนเปอร์เซ็นต์เมื่อสอบเทียบไม่ผ่านหรือตัวอย่างในช่วงคะแนนไม่พอ','Probability withheld for calibration or sample limits.')}</p>}
      <p>{t('Range of 15 closed bars. Zone 2 uses the extreme. Zone 1 shifts inward by half ATR. Stop distance is one ATR.')}</p>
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
