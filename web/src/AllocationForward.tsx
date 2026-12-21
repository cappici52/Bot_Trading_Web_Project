import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'
import { ForwardReview } from './ForwardReview'
import { GapRecovery } from './GapRecovery'

const names={active:'Trend allocation',passive:'Buy and hold'}
type Role=keyof typeof names
const roles=Object.keys(names) as Role[]
const periods={daily:'Daily',weekly:'Weekly',monthly:'Monthly'}
type Period=keyof typeof periods
const labels:Record<string,string>={
  running:'RUNNING',waiting:'Waiting for fresh quotes',history:'Waiting for complete candles',halted:'Emergency stop',
  locked:'Study configuration mismatch',complete:'Study completed',up:'Uptrend',range:'Sideways',down:'Downtrend',
  unchanged:'Target unchanged',below_minimum:'Below venue minimum',cash:'Cash only',matched:'Initial volatility match',retry:'Incomplete previous order',
}
type Row={equity:number|null;net:number|null;cash:number;vol:number|null;blocked:boolean;fills:number;fees:number;pending:number}
type Action={symbol:string;role:Role;side:string;quantity?:string;filled?:number;reason:string;status?:string;error?:string}
type Decision=Record<Role,number>&{day:number;at:number;regime:string;fast:number;slow:number;close:number;actions:Action[]}
type Report={state:string;started:number|null;completed:number|null;earliest_end:number|null;observed:number;capital:number;
  updated:number|null;gaps:number;rows:Partial<Record<Role,Row>>;decisions:Decision[];
  periods:Partial<Record<Period,(Record<Role,number>&{period:string;at:number})[]>>}

export function AllocationForward({halted}:{halted:boolean}){
  const {t,format,timestamp}=useLocale()
  const [report,set]=useState<Report|null>()
  const [period,choose]=useState<Period>('daily')
  const [day,select]=useState(0)
  const [now,tick]=useState(Date.now)
  useEffect(()=>{
    const controller=new AbortController()
    let timer:number
    async function refresh(){
      try{
        const next=await api<Report>('/allocation-forward',{signal:controller.signal})
        if(!controller.signal.aborted)set(next)
      }catch{if(!controller.signal.aborted)set(null)}
      if(!controller.signal.aborted)timer=window.setTimeout(refresh,3000)
    }
    void refresh()
    const clock=window.setInterval(()=>tick(Date.now()),1000)
    return ()=>{controller.abort();clearTimeout(timer);clearInterval(clock)}
  },[])
  if(!report)return <div className="panel panel-pad">{t(report===undefined?'Loading…':'Unavailable')}
    {report===null && location.port==='8777' && <a className="sky" href="http://127.0.0.1:8778/#phase15"> · {t('Open Phase 15 on port 8778')}</a>}
  </div>
  const fresh=!halted && report.state==='running' && report.updated!==null && now-report.updated<=5000 && now>=report.updated-1000
  const status=report.completed?'complete':halted?'halted':report.state==='running'&&!fresh?'waiting':report.state
  const latest=report.decisions[0]
  const decision=report.decisions.find(d=>d.day===day)??latest
  const rows=report.periods[period]??[]
  const pct=(n:number|null)=>n==null?'—':format(n,3)+'%'
  const net=(n:number|null)=><span className={!n?'':n>0?'positive':'negative'}>{pct(n)}</span>
  const heads=(keys:string[])=>keys.map(k=><th key={k}>{t(k)}</th>)
  return <>
    <section className="panel">
      <div className="desk-row">
        <h2>{t('Phase 15 · 90 days')}</h2>
        <span className={fresh?'tag tag-live':'tag'}>{t(labels[status])}</span>
        <span className="hint ms-auto">{t('Observed days')} · {report.observed} / 90 · {t('Recorded interruptions')} {report.gaps}</span>
      </div>
      <div className="panel-pad">
        <p>{t('Starting cash per portfolio')} · {format(report.capital)} USDT · {t('Live simulation')}</p>
        <p className="hint">{t('Start')} · {report.started?timestamp(report.started):'—'} · {t(report.completed?'Study completed':'Earliest finish')} · {report.completed?timestamp(report.completed):report.earliest_end?timestamp(report.earliest_end):'—'}</p>
        <p className="hint">{t('Independent of the main bot. Emergency stop applies to this server. Requires 90 elapsed days and 90 daily observations.')}</p>
      </div>
      <div className="table-scroll"><table><thead><tr>
        {heads(['Strategy','Basket target','Marked equity','Net return','Available cash','Annualized volatility','Fills','Fees','PENDING'])}
      </tr></thead><tbody>{roles.map(k=>{
        const r=report.rows[k]
        if(!r)return null
        return <tr key={k}><th>{t(names[k])} {r.blocked&&t('Risk limit')}</th>
          <td>{latest?pct(latest[k]*100):'—'}</td><td>{format(fresh||report.completed?r.equity:null)}</td>
          <td>{net(fresh||report.completed?r.net:null)}</td><td>{format(r.cash)}</td><td>{pct(r.vol)}</td>
          <td>{r.fills}</td><td>{format(r.fees,4)}</td><td>{r.pending}</td></tr>
      })}</tbody></table></div>
      <p className="panel-pad hint">{t('BTC sets the daily target at 01:00 UTC. The passive target uses the prior 45 days once. Position sizes can differ after fills and risk checks.')}</p>
    </section>
    {report.started && <GapRecovery started={report.started}/>}
    {report.started && <ForwardReview started={report.started}/>}
    <section className="panel">
      <div className="desk-row"><h2>{t('Period returns')}</h2>
        {(Object.keys(periods) as Period[]).map(k=><button key={k} aria-pressed={k===period} onClick={()=>choose(k)}>{t(periods[k])}</button>)}
      </div>
      <div className="table-scroll"><table><thead><tr>{heads(['Period','Trend allocation','Buy and hold','Last observation'])}</tr></thead>
        <tbody>{rows.map(r=><tr key={r.period}><th>{r.period}</th><td>{net(r.active)}</td><td>{net(r.passive)}</td><td>{timestamp(r.at)}</td></tr>)}</tbody></table></div>
      <p className="panel-pad hint">{t('UTC periods use the last observed bid marks. The current period is provisional. Missing periods are skipped.')}</p>
    </section>
    {decision&&<section className="panel">
      <div className="desk-row"><h2>{t('Decision log')}</h2>
        <select value={day} aria-label={t('Decision date')} onChange={e=>select(Number(e.target.value))}>
          <option value={0}>{t('Latest decision')}</option>
          {report.decisions.map(d=><option value={d.day} key={d.day}>{new Date(d.day).toISOString().slice(0,10)} UTC</option>)}
        </select>
      </div>
      <div className="panel-pad">
        <p>{timestamp(decision.at)} · BTC · {t(labels[decision.regime])} · {t('Daily close')} {format(decision.close)} · EMA10 {format(decision.fast)} · EMA30 {format(decision.slow)}</p>
        <p className="hint">{t('Close > EMA10 > EMA30 targets 50%. Close < EMA10 < EMA30 targets cash. Otherwise the target is 20%.')}</p>
      </div>
      <div className="table-scroll"><table><thead><tr>{heads(['Strategy','Asset','Action','Reason','Quantity','Filled quantity','Status'])}</tr></thead>
        <tbody>{decision.actions.map(a=><tr key={a.role+a.symbol}>
          <th>{t(names[a.role])}</th><td>{a.symbol}</td><td>{t(a.side)}</td><td>{t(labels[a.reason])}</td>
          <td>{a.quantity??'—'}</td><td>{format(a.filled,8)}</td>
          <td>{a.status?t(a.status):a.error?t('REJECTED'):'—'} {a.error&&t(a.error)}</td>
        </tr>)}</tbody></table></div>
    </section>}
  </>
}
