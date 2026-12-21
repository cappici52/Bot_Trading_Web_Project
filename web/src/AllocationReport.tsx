import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'

const states={up:'Uptrend',range:'Sideways',down:'Downtrend'}
const portfolios={active:'Trend allocation',passive:'Buy and hold'}
type State=keyof typeof states
type Pair<T>=Record<keyof typeof portfolios,T>
type Cases<T>={normal:T;stress:T}
type Metrics={net:number;vol:number;drawdown:number;cost:number;batches:number;exposure:number}
type Summary=Metrics & {sharpe:number|null;by_state:Record<State,number|null>}
type Report=Cases<Pair<Summary> & {lower:number}> & {
  trials:number;days:Record<State,number>;targets:Record<State,number>
  folds:(Cases<Pair<Metrics>> & {start:number;end:number;weight:number})[]
}
const date=(ms:number)=>new Date(ms).toISOString().slice(0,10)

export function AllocationReport(){
  const {t,format}=useLocale()
  const [data,set]=useState<Report|null>()
  const [cost,choose]=useState<'normal'|'stress'>('normal')
  useEffect(()=>{
    const controller=new AbortController()
    api<Report|null>('/allocation-audit',{signal:controller.signal})
      .then(value=>{if(!controller.signal.aborted)set(value)})
      .catch(()=>{if(!controller.signal.aborted)set(null)})
    return ()=>controller.abort()
  },[])
  if(!data)return <p className="panel panel-pad hint">{t(data===undefined?'Loading…':'No local audit. See README for the validation command.')}</p>
  const row=data[cost]
  const pct=(n:number)=>format(n,2)+'%'
  const net=(n:number|null)=>n==null?'—':<span className={n>0?'positive':n<0?'negative':''}>{pct(n)}</span>
  const heads=(keys:string[])=>keys.map(k=><th key={k}>{t(k)}</th>)
  return <>
    <section className="panel">
      <div className="desk-row">
        <h2>{t('Phase 12 · Portfolio allocation')}</h2>
        <button aria-pressed={cost==='normal'} onClick={()=>choose('normal')}>{t('Standard costs')}</button>
        <button aria-pressed={cost==='stress'} onClick={()=>choose('stress')}>{t('Higher costs')}</button>
        <span className="tag ms-auto">{t('Cumulative trials')} · {data.trials}</span>
      </div>
      <div className="panel-pad">
        <b className="gold">{t('Research only. No change to the paper bot.')}</b>
        <p className="hint">{t('Each portfolio starts with 10,000 USDT per window. Buy and hold targets the previous 45 days of trend portfolio volatility. Actual risks can differ.')}</p>
      </div>
      <div className="table-scroll"><table><thead><tr>
        {heads(['Strategy','Net return','Worst drawdown','Annualized volatility','Sharpe','Average exposure','Costs (USDT)','Order batches'])}
      </tr></thead><tbody>{(Object.keys(portfolios) as (keyof typeof portfolios)[]).map(key=>{
        const m=row[key]
        return <tr key={key}><th>{t(portfolios[key])}</th><td>{net(m.net)}</td><td>{pct(m.drawdown)}</td>
          <td>{pct(m.vol)}</td><td>{m.sharpe==null?'—':format(m.sharpe,2)}</td><td>{pct(m.exposure)}</td>
          <td>{format(m.cost,2)}</td><td>{m.batches}</td></tr>
      })}</tbody></table></div>
      <p className="panel-pad hint">{t('Excess lower bound')} · {net(row.lower)} · {t('A non-positive lower bound leaves the advantage over buy and hold unproven.')}</p>
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t('Returns by BTC trend')}</h2><span className="hint">BTC / ETH / SOL · UTC</span></div>
      <div className="table-scroll"><table><thead><tr>
        {heads(['Market regime','Days','Basket target','Cash target','Trend allocation','Buy and hold'])}
      </tr></thead><tbody>{(Object.keys(states) as State[]).map(key=><tr key={key}>
        <th>{t(states[key])}</th><td>{data.days[key]}</td><td>{pct(data.targets[key])}</td><td>{pct(100-data.targets[key])}</td>
        <td>{net(row.active.by_state[key])}</td><td>{net(row.passive.by_state[key])}</td>
      </tr>)}</tbody></table></div>
      <p className="panel-pad hint">{t('Targets change at 01:00 UTC after the daily signal. Daily results include the first hour and trading costs. Higher costs add 5 bps each to fees and slippage.')}</p>
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t('60-day test windows')}</h2><span className="hint">{t(cost==='normal'?'Standard costs':'Higher costs')}</span></div>
      <div className="table-scroll"><table><thead><tr>
        {heads(['UTC','Initial buy and hold weight','Trend allocation','Buy and hold','Trend portfolio volatility','Buy and hold volatility'])}
      </tr></thead><tbody>{data.folds.map(f=><tr key={f.start}>
        <th>{date(f.start)} – {date(f.end-1)}</th><td>{pct(f.weight)}</td>
        <td>{net(f[cost].active.net)}</td><td>{net(f[cost].passive.net)}</td>
        <td>{pct(f[cost].active.vol)}</td><td>{pct(f[cost].passive.vol)}</td>
      </tr>)}</tbody></table></div>
    </section>
  </>
}
