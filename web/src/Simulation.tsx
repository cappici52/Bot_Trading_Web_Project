import { useEffect, useState } from 'react'
import { api, type State } from './api'
import { useLocale } from './locale'

export type Observation = {
  imbalance:number|null; delta:number|null
  score:number|null; detail:string|null
  aligned:number|null; confirmed:number|null
  id:number; symbol:string; frame:string; side:string; level:number; risk:number; created:number; zone:number
  status:string; reason:string; regime:string|null; budget:number; quantity:number; entry:number|null
  opened:number|null; exit:number|null; closed:number|null; pnl:number|null; protected:number; exit_reason:string|null
}

export function useObservations(enabled: boolean) {
  const [data, set] = useState<Observation[] | null>(null)
  useEffect(() => {
    if (!enabled) return
    const controller = new AbortController()
    let timer: number
    async function load() {
      try {
        const rows = await api<Observation[]>('/observations', {signal:controller.signal})
        if (!controller.signal.aborted) set(rows)
      } catch { if (!controller.signal.aborted) set(null) }
      if (!controller.signal.aborted) timer = window.setTimeout(load, 5000)
    }
    void load()
    return () => {controller.abort(); clearTimeout(timer)}
  }, [enabled])
  return data
}

const groups = ['Managed','Uncapped','Blocked','Rejected setups'] as const
const filters = ['Closed','Active','All'] as const
function summary(rows: Observation[]) {
  const closed = rows.filter(r=>r.status==='CLOSED').sort((a,b)=>a.closed!-b.closed!)
  let balance=1000, peak=1000, low=1000, drawdown=0, wins=0, losses=0
  for(const r of closed) {
    const net=r.pnl!
    balance+=net
    peak=Math.max(peak,balance)
    low=Math.min(low,balance)
    drawdown=Math.max(drawdown,100*(peak-balance)/peak)
    if(net>0) wins++
    if(net<0) losses++
  }
  return {balance,peak,low,drawdown,wins,losses,flat:closed.length-wins-losses,
    rate:wins+losses ? 100*wins/(wins+losses) : null}
}

export function Simulation({state, rows, plot}: {state: State; rows: Observation[] | null; plot: (r:Observation)=>void}) {
  const {t,format,timestamp}=useLocale()
  const [group,setGroup]=useState<typeof groups[number]>('Managed')
  const [view,setView]=useState<typeof filters[number]>('Active')
  const [source,setSource]=useState('All')
  const [size,setSize]=useState(12)
  const [page,setPage]=useState(0)
  const [compare,toggle]=useState(false)
  const [strict,strictMode]=useState(false)
  if(!rows) return <p className="hint">{t('Unavailable')}</p>
  const cohort=strict?rows.filter(r=>r.aligned):rows
  const accepted=cohort.filter(r=>r.status!=='REJECTED')
  const managed=accepted.filter(r=>!['Directional heat','Total heat','No hedge'].includes(r.reason))
  const data=group==='Managed'?managed:group==='Uncapped'?accepted:group==='Blocked'?accepted.filter(r=>!managed.includes(r)):cohort.filter(r=>r.status==='REJECTED')
  const filtered=data.filter(r=>source==='All'||r.frame===source)
  const subset=(f:string)=>filtered.filter(r=>f==='All'||(f==='Closed'?r.status==='CLOSED':['WAIT','READY','OPEN','EXIT'].includes(r.status)))
  const current=subset(view)
  const pages=Math.max(1,Math.ceil(current.length/size)), index=Math.min(page,pages-1)
  const metrics=(book:Observation[],title:string)=>{
    const stats=summary(book)
    const open=book.filter(r=>['OPEN','EXIT'].includes(r.status))
    const heat=open.reduce((v,r)=>v+(r.protected?0:r.budget),0)
    const floating=open.map(r=>{
      const q=state.assets.find(a=>a.symbol===r.symbol)?.quote
      return q ? (r.side==='BUY'?q.bid-r.entry!:r.entry!-q.ask)*r.quantity : null
    })
    const equity=floating.includes(null)?null:stats.balance+floating.reduce<number>((s,n)=>s+(n??0),0)
    return <section className="panel panel-pad">
      <div className="flex flex-wrap items-center gap-3"><h2>{t(title)} · 1,000 USDT</h2>
        <span className="hint">{t('Peak / low')} {format(stats.peak)} / {format(stats.low)}</span></div>
      <dl className="sim-kpi">{[
        ['Balance',format(stats.balance)],['Marked equity',format(equity)],['Peak drawdown',format(stats.drawdown)+'%'],
        ['Win rate',stats.rate==null?'—':format(stats.rate,1)+'%'],['Win / flat / loss',[stats.wins,stats.flat,stats.losses].join(' / ')],
        ['Open risk',format(heat)+' USDT'],
      ].map(([label,value])=><div key={label}><dt>{t(label)}</dt><dd>{value}</dd></div>)}</dl>
      {title==='Managed' && <><progress className="w-full accent-amber-400" max={250} value={heat} aria-label={t('Open risk')}/>
        <p className="hint">{t('Risk limits: 25% total, 15% per side, no hedging. Protected trades release budget.')}</p></>}
    </section>
  }
  return <>
    <div className="desk-row"><h2>{t('Simulation & analytics')}</h2>
      <button aria-pressed={!strict} onClick={()=>{strictMode(false);setPage(0)}}>{t('All setups')}</button>
      <button aria-pressed={strict} onClick={()=>{strictMode(true);setPage(0);setView('All')}}>{t('Trend aligned')}</button>
      <span className="tag">{t(state.halted?'HALTED':'Observation only')}</span>
      <button aria-pressed={compare} onClick={()=>toggle(!compare)}>{t('Compare uncapped')}</button></div>
    {strict && <p className="hint">{t('Confirmed subset with 1h ADX ≥ 25 and EMA 20/50 alignment. Original risk decisions retained.')}</p>}
    <p className="hint">{t('Independent research on fresh quotes. No orders. Latest 2,000 scenarios. Drawdown uses closed results. Open marks exclude exit costs.')}</p>
    {metrics(managed,'Managed')}{compare && metrics(accepted,'Uncapped')}
    <section className="panel">
      <div className="desk-row">{groups.map(g=><button key={g} aria-pressed={group===g} onClick={()=>{setGroup(g);setPage(0);setView(g==='Rejected setups'?'All':'Active')}}>{t(g)}</button>)}
        <div className="desk-tools">{filters.map(f=><button key={f} aria-pressed={view===f} onClick={()=>{setView(f);setPage(0)}}>{t(f)} ({subset(f).length})</button>)}
        <select aria-label={t('Source timeframe')} value={source} onChange={e=>{setPage(0);setSource(e.target.value)}}>
          {['All','1h','15m'].map(x=><option key={x} value={x}>{t(x)}</option>)}</select></div>
      </div>
      <details className="panel-pad"><summary>{t('Performance by regime')}</summary>
        {[...new Set(filtered.filter(r=>r.status==='CLOSED').map(r=>r.regime))].map(k=>{
          const stats=summary(filtered.filter(r=>r.regime===k))
          return <p key={k}>{t(k??'Unknown')} · {stats.wins} / {stats.flat} / {stats.losses} · {format(stats.balance-1000)} USDT</p>
        })}{!subset('Closed').length && <p className="hint">{t('No closed observations')}</p>}</details>
      <div className="table-scroll"><table><thead><tr>{['Time','Asset','TF','Side','Initial score','Status','Entry','SL','TP2','Exit','Realized P&L','Reason','Chart','Initial imbalance (%)','Initial 1m delta (USDT)'].map(k=><th key={k}>{t(k)}</th>)}</tr></thead>
      <tbody>{current.slice(index*size,(index+1)*size).map(r=>{
        const sign=r.side==='BUY'?1:-1, entry=r.entry??r.level
        return <tr key={r.id}><td>{timestamp(r.opened??r.created)}</td><th>{r.symbol}</th><td>{r.frame}</td>
          <td className={sign===1?'positive':'negative'}>{t(r.side)}</td><td>{r.score??'—'}</td><td>{t(r.status)} {r.protected?'BE+':''}</td>
          <td>{format(entry)}</td><td>{format(entry-sign*r.risk)}</td><td>{format(entry+2*sign*r.risk)}</td>
          <td>{format(r.exit)}</td><td className={(r.pnl??0)<0?'negative':''}>{format(r.pnl)}</td>
          <td>{[r.reason,r.detail,r.exit_reason].filter(Boolean).map(v=>t(v!)).join(' · ')||'—'}</td>
          <td><button className="sky" onClick={()=>plot(r)}>{t('Chart')} ↗</button></td>
          <td>{format(r.imbalance)}</td><td>{format(r.delta)}</td></tr>
      })}</tbody></table></div>
      {!current.length && <p className="empty">{t('No observations in this view')}</p>}
      <div className="desk-row"><select aria-label={t('Rows per page')} value={size} onChange={e=>{setSize(+e.target.value);setPage(0)}}>
        {[10,12,15].map(n=><option key={n}>{n}</option>)}</select>
        <button disabled={!index} onClick={()=>setPage(index-1)}>{t('Previous')}</button>{index+1} / {pages}
        <button disabled={index===pages-1} onClick={()=>setPage(index+1)}>{t('Next')}</button>
      </div>
    </section>
  </>
}
