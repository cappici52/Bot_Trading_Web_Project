import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'

const rules = {
  previous: 'Phase 8 · Trend + spacing + ATR',
  up: 'Uptrend · 24h breakout',
  down: 'Downtrend · RSI recovery',
  range: 'Sideways · Bollinger rebound',
}
type Rule = keyof typeof rules
const keys = Object.keys(rules) as Rule[]
type Scenarios<T> = {normal:T; stress:T}
type Result = {closed:number; net:number}
type Summary = Result & {positive:number; worst:number; interval:[number,number]|null; lower:number|null}
type Report = {
  trials:number
  rows:Record<Rule, Scenarios<Summary> & {passed:boolean}>
  folds:{start:number; end:number; rows:Record<Rule,Scenarios<Result>>}[]
}
const date = (time:number) => new Date(time).toISOString().slice(0,10)

export function RegimeAudit() {
  const {t,format}=useLocale()
  const [data,setData]=useState<Report|null>()
  const [cost,setCost]=useState<keyof Scenarios<Result>>('normal')
  useEffect(()=>{
    const controller=new AbortController()
    api<Report|null>('/regime-audit',{signal:controller.signal})
      .then(value=>{if(!controller.signal.aborted)setData(value)})
      .catch(()=>{if(!controller.signal.aborted)setData(null)})
    return ()=>controller.abort()
  },[])
  if(!data)return <p className="panel panel-pad hint">{t(data===undefined?'Loading…':'No local audit. See README for the validation command.')}</p>
  const pct=(n:number)=>format(n,3)+'%'
  const net=(n:number)=><span className={n===0?'':n>0?'positive':'negative'}>{pct(n)}</span>
  return <>
    <section className="panel">
      <div className="desk-row">
        <h2>{t('Phase 10 · Regime strategies')}</h2>
        <button aria-pressed={cost==='normal'} onClick={()=>setCost('normal')}>{t('Standard costs')}</button>
        <button aria-pressed={cost==='stress'} onClick={()=>setCost('stress')}>{t('Higher costs')}</button>
        <span className="tag ms-auto">{t('Cumulative trials')} · {data.trials}</span>
      </div>
      <div className="panel-pad">
        <b className="gold">{t('Research only. No change to the paper bot.')}</b>
        <p className="hint">{t('Each strategy trades independently. A downtrend entry buys a rebound without short selling. Higher costs add 5 bps each to fees and slippage.')}</p>
      </div>
      <div className="table-scroll"><table><thead><tr>
        {['Strategy','Closed','Net return','Profitable windows','Worst drawdown','95% interval per trade (USDT)','Excess lower bound','Both cost scenarios'].map(k=><th key={k}>{t(k)}</th>)}
      </tr></thead><tbody>{keys.map(key=>{
        const row=data.rows[key], m=row[cost]
        return <tr key={key}>
          <th>{t(rules[key])}</th><td>{m.closed}</td><td>{net(m.net)}</td>
          <td>{m.positive} / {data.folds.length}</td><td>{pct(m.worst)}</td>
          <td>{m.interval?m.interval.map(v=>format(v,2)).join(' … '):'—'}</td>
          <td>{m.lower===null?'—':net(m.lower)}</td>
          <td className={key==='previous'?'':row.passed?'positive':'gold'}>{key==='previous'?'—':t(row.passed?'Passed for review only':'Did not qualify')}</td>
        </tr>
      })}</tbody></table></div>
      <p className="panel-pad hint">{t('Both scenarios require 30 closes, positive return and positive lower bounds for average profit and excess return over Phase 8.')}</p>
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t('90-day walk-forward results')}</h2><span className="hint">BTC / ETH / SOL · {t(cost==='normal'?'Standard costs':'Higher costs')}</span></div>
      <div className="table-scroll"><table><thead><tr>
        <th>UTC</th>{keys.map(key=><th key={key}>{t(rules[key])}</th>)}
      </tr></thead><tbody>{data.folds.map(fold=><tr key={fold.start}>
        <th>{date(fold.start)} – {date(fold.end-1)}</th>
        {keys.map(key=><td key={key}>{net(fold.rows[key][cost].net)} <span className="hint">({fold.rows[key][cost].closed})</span></td>)}
      </tr>)}</tbody></table></div>
      <p className="panel-pad hint">{t('Parentheses show closed trades. Returns include open positions at the end of each window. Each window starts in cash.')}</p>
    </section>
  </>
}
