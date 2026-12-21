import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'

export const names: Record<string,string> = {
  A:'Technical baseline', B:'Trend following', C:'Mean reversion', D:'Momentum',
  E:'Technical + book imbalance', F:'Technical + volume delta', G:'Technical + ML', H:'Buy and hold',
}
type Group = {closed:number; wins:number; net:number}
type Row = {
  role:string; equity:number|null; net:number|null; drawdown:number; rank?:number
  enabled:boolean; blocked:boolean; held:string[]; pending:number; fees:number; slippage:number
  regimes:Record<string,Group>; closed:number; wins:number; green:number; days:number
}
type Report = {
  started:number; updated:number; fresh:boolean; halted:boolean; capital:number; allocation:number
  fee:number; slippage:number; latency:number; rows:Row[]
  decisions:{symbol:string; at:number; regime:string; actions:Record<string,string>; version:string|null}[]
}

export function League({halted}:{halted:boolean}) {
  const {t,format,timestamp}=useLocale()
  const [report,set]=useState<Report|null>()
  const [selected,select]=useState('A')
  const [now,tick]=useState(Date.now)
  useEffect(()=>{
    const controller=new AbortController()
    let timer:number
    async function refresh(){
      try {
        const data=await api<Report>('/league',{signal:controller.signal})
        if(!controller.signal.aborted) {set(data);tick(Date.now())}
      } catch {if(!controller.signal.aborted) set(null)}
      if(!controller.signal.aborted) timer=window.setTimeout(refresh,3000)
    }
    void refresh()
    const clock=window.setInterval(()=>tick(Date.now()),1000)
    return ()=>{controller.abort();clearTimeout(timer);clearInterval(clock)}
  },[])
  if (!report) return <p className="hint">{t(report===null?'Unavailable':'Loading…')}</p>
  const stopped=halted||report.halted
  const fresh=!stopped && report.fresh && now-report.updated<=5000
  const row=report.rows.find(r=>r.role===selected)!
  const pct=(v:number|null)=>v==null?'—':format(v,3)+'%'
  const rate=(wins:number,n:number)=>n?format(wins*100/n,1)+'%':'—'
  const title=(key:string)=>key+' · '+t(names[key])
  const columns=(keys:string[])=>keys.map(k=><th key={k}>{t(k)}</th>)
  const ranked=report.rows.filter(r=>r.rank!=null)
  return <>
    <section className="panel">
      <div className="desk-row">
        <h2>{t('Strategy leaderboard')}</h2>
        <span className={fresh?'tag tag-live':'tag'}>{t(stopped?'HALTED':fresh?'Live simulation':'Waiting for fresh quotes')}</span>
        <span className="hint ms-auto">{t('League start')} · {timestamp(report.started)}</span>
      </div>
      <div className="panel-pad">
        <p>{t('Starting cash per portfolio')} · <b>{format(report.capital)} USDT</b> · {t('Allocation cap')} {format(report.allocation,1)}%</p>
        <p className="hint">{t('Fees')} {format(report.fee)} bps · {t('Slippage')} {format(report.slippage)} bps · {report.latency} ms · BTC / ETH / SOL</p>
        <p className="hint">{t('Independent paper portfolios run while the main bot is paused. Emergency stop applies to all.')}</p>
      </div>
      <div className="table-scroll"><table>
        <thead><tr>{columns(['Rank','Strategy','Marked equity','Net return','Peak drawdown','Closed','Win rate','Profitable days','Held assets'])}</tr></thead>
        <tbody>{report.rows.map(r=><tr key={r.role} className={r.role===selected?'desk-active':''}>
          <th>{fresh && ranked.length>=2?r.rank??'—':'—'}</th>
          <td><button className="sky" aria-pressed={r.role===selected} onClick={()=>select(r.role)}>{title(r.role)}</button>
            {!r.enabled && <p className="hint">{t('Awaiting promoted models')}</p>}
            {r.blocked && <p className="negative">{t('Risk limit')}</p>}
          </td>
          <td>{format(fresh?r.equity:null)}</td>
          <td className={!fresh||!r.net?'':r.net>0?'positive':'negative'}>{pct(fresh?r.net:null)}</td>
          <td>{pct(r.drawdown)}</td><td>{r.closed}</td><td>{rate(r.wins,r.closed)}</td>
          <td>{r.days?r.green+' / '+r.days:'—'}</td>
          <td>{r.held.map(s=>s.replace(/USDT$/,'')).join(' · ')||'—'} {r.pending>0 && t('PENDING')+' ×'+r.pending}</td>
        </tr>)}</tbody>
      </table></div>
      <p className="hint panel-pad">{t('Provisional rank by net return minus peak drawdown. Ties use profitable UTC days among days with exits. Two participating portfolios required.')}</p>
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t('Performance by regime')}</h2>
        <select aria-label={t('Strategy')} value={selected} onChange={e=>select(e.target.value)}>
          {Object.keys(names).map(k=><option key={k} value={k}>{title(k)}</option>)}
        </select>
        <span className="hint">{t('Fees')} {format(row.fees,4)} · {t('Slippage')} {format(row.slippage,4)} USDT</span>
      </div>
      {row.closed ? <div className="table-scroll"><table>
        <thead><tr>{columns(['Market regime','Closed','Win rate','Realized P&L','Net per trade'])}</tr></thead>
        <tbody>{Object.entries(row.regimes).map(([regime,g])=><tr key={regime}>
          <th>{t(regime)}</th><td>{g.closed}</td><td>{rate(g.wins,g.closed)}</td>
          <td>{format(g.net,4)}</td><td>{format(g.net/g.closed,4)}</td>
        </tr>)}</tbody>
      </table></div>:<p className="hint panel-pad">{t('No closed observations')}</p>}
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t('Latest hourly decisions')}</h2><span className="hint">{t('Signals are not fills.')}</span></div>
      {report.decisions.length ? <div className="table-scroll"><table>
        <thead><tr>{columns(['Time','Asset','Market regime','A','B','C','D','E','F','G'])}</tr></thead>
        <tbody>{report.decisions.map(d=><tr key={d.symbol}><td>{timestamp(d.at)}</td><th>{d.symbol}</th>
          <td>{t(d.regime)}</td>{Object.keys(names).slice(0,7).map(k=><td key={k}>
            {k==='G'&&!d.version?'—':t(d.actions[k])}</td>)}</tr>)}</tbody>
      </table></div> : <p className="hint panel-pad">{t('Waiting for the next live hourly close.')}</p>}
      <p className="hint panel-pad">{t('E and F filter buys only. G requires promoted hourly models on all three assets. H buys at startup within risk limits and holds without stops.')}</p>
    </section>
  </>
}
