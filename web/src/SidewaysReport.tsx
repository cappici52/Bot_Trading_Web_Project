import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'

const labels={
  baseline:'Phase 12 on 4h bars', cash:'Cash during sideways markets',
  spacing:'Space out increases', breakout:'Confirm breakouts', combined:'All three filters',
}
type Rule=keyof typeof labels
const keys=Object.keys(labels) as Rule[]
type Cases<T>={normal:Record<Rule,T>;stress:Record<Rule,T>}
type Summary={net:number; drawdown:number; exposure:number; batches:number; cost:number;
  by_state:{range:number|null}; lower:number|null}
type Report=Cases<Summary> & {
  trials:number; range_days:number
  diagnostics:{events:number;strong:number;failed:number;confirmed:number;confirmed_failed:number}
  folds:(Cases<number> & {start:number;end:number})[]
}
const date=(ms:number)=>new Date(ms).toISOString().slice(0,10)

export function SidewaysReport(){
  const {t,format}=useLocale()
  const [data,set]=useState<Report|null>()
  const [cost,choose]=useState<'normal'|'stress'>('normal')
  useEffect(()=>{
    const controller=new AbortController()
    api<Report|null>('/sideways-audit',{signal:controller.signal})
      .then(value=>{if(!controller.signal.aborted)set(value)})
      .catch(()=>{if(!controller.signal.aborted)set(null)})
    return ()=>controller.abort()
  },[])
  if(!data)return <p className="panel panel-pad hint">{t(data===undefined?'Loading…':'No local audit. See README for the validation command.')}</p>
  const pct=(n:number)=>format(n,2)+'%'
  const net=(n:number|null)=>n==null?'—':<span className={n>0?'positive':n<0?'negative':''}>{pct(n)}</span>
  const ratio=(n:number,total:number)=>total?n+' / '+total+' · '+pct(100*n/total):'—'
  const d=data.diagnostics
  return <>
    <section className="panel">
      <div className="desk-row">
        <h2>{t('Phase 13 · Sideways markets')}</h2>
        <button aria-pressed={cost==='normal'} onClick={()=>choose('normal')}>{t('Standard costs')}</button>
        <button aria-pressed={cost==='stress'} onClick={()=>choose('stress')}>{t('Higher costs')}</button>
        <span className="tag ms-auto">{t('Cumulative trials')} · {data.trials}</span>
      </div>
      <div className="panel-pad">
        <b className="gold">{t('Research only. No change to the paper bot.')}</b>
        <p className="hint">{t('All rules use the same 4h bars. Sideways returns include the first four hours before selling and execution costs.')} · {t('Sideways')} {data.range_days} {t('Days')}</p>
      </div>
      <div className="table-scroll"><table><thead><tr>
        {['Strategy','Net return','Sideways','Worst drawdown','Average exposure','Order batches','Costs (USDT)','Excess lower bound'].map(k=><th key={k}>{t(k)}</th>)}
      </tr></thead><tbody>{keys.map(key=>{
        const m=data[cost][key]
        return <tr key={key}><th>{t(labels[key])}</th><td>{net(m.net)}</td><td>{net(m.by_state.range)}</td>
          <td>{pct(m.drawdown)}</td><td>{pct(m.exposure)}</td><td>{m.batches}</td>
          <td>{format(m.cost,2)}</td><td>{net(m.lower)}</td></tr>
      })}</tbody></table></div>
      <p className="panel-pad hint">{t('The excess lower bound compares each filter with Phase 12. Higher costs add 5 bps each to fees and slippage.')}</p>
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t('BTC breakout checks')}</h2></div>
      <div className="panel-pad">
        <dl className="sim-kpi">
          <div><dt>{t('Above 20-day high')}</dt><dd>{d.events}</dd></div>
          <div><dt>{t('Volume and range passed')}</dt><dd>{d.strong}</dd></div>
          <div><dt>{t('Held through next close')}</dt><dd>{d.confirmed}</dd></div>
          <div><dt>{t('Failed within three days')}</dt><dd>{ratio(d.failed,d.events)}</dd></div>
          <div><dt>{t('Failed among confirmed')}</dt><dd>{ratio(d.confirmed_failed,d.confirmed)}</dd></div>
        </dl>
        <p className="hint">{t('Failure means a close back at or below resistance within three days of the breakout. Confirmation already excludes first-day failures. Counts describe signals, not trades.')}</p>
      </div>
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t('60-day test windows')}</h2><span className="hint">BTC / ETH / SOL · {t(cost==='normal'?'Standard costs':'Higher costs')}</span></div>
      <div className="table-scroll"><table><thead><tr>
        <th>UTC</th>{keys.map(k=><th key={k}>{t(labels[k])}</th>)}
      </tr></thead><tbody>{data.folds.map(f=><tr key={f.start}>
        <th>{date(f.start)} – {date(f.end-1)}</th>{keys.map(k=><td key={k}>{net(f[cost][k])}</td>)}
      </tr>)}</tbody></table></div>
    </section>
  </>
}
