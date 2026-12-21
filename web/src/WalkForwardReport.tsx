import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'

const regimes = {
  previous: 'Phase 8 · Trend + spacing + ATR',
  up: 'Uptrend · 24h breakout',
  down: 'Downtrend · RSI recovery',
  range: 'Sideways · Bollinger rebound',
}
const timeframes = {
  previous: regimes.previous,
  hold: 'Buy and hold',
  shorter: 'Hold up to 4h',
  longer: 'Hold up to 24h',
}
type Scenarios<T> = {normal:T; stress:T}
type Result = {closed:number; net:number}
type Summary = Result & {positive?:number; cost?:number; hours?:number|null; worst:number; interval:[number,number]|null; lower:number|null}
type Report = {
  trials:number
  rows:Record<string, Scenarios<Summary> & {passed:boolean}>
  folds:{start:number; end:number; rows:Record<string,Scenarios<Result>>}[]
}
const date = (time:number) => new Date(time).toISOString().slice(0,10)

export function WalkForwardReport({multi}:{multi:boolean}) {
  const rules:Record<string,string>=multi?timeframes:regimes
  const keys=Object.keys(rules)
  const {t,format}=useLocale()
  const [data,setData]=useState<Report|null>()
  const [cost,setCost]=useState<keyof Scenarios<Result>>('normal')
  useEffect(()=>{
    const controller=new AbortController()
    api<Report|null>(multi?'/timeframe-audit':'/regime-audit',{signal:controller.signal})
      .then(value=>{if(!controller.signal.aborted)setData(value)})
      .catch(()=>{if(!controller.signal.aborted)setData(null)})
    return ()=>controller.abort()
  },[multi])
  if(!data)return <p className="panel panel-pad hint">{t(data===undefined?'Loading…':'No local audit. See README for the validation command.')}</p>
  const pct=(n:number)=>format(n,3)+'%'
  const net=(n:number)=><span className={n===0?'':n>0?'positive':'negative'}>{pct(n)}</span>
  const shortCost=data.rows.shorter?.[cost].cost
  const longCost=data.rows.longer?.[cost].cost
  return <>
    <section className="panel">
      <div className="desk-row">
        <h2>{t(multi?'Phase 11 · Multiple timeframes':'Phase 10 · Regime strategies')}</h2>
        <button aria-pressed={cost==='normal'} onClick={()=>setCost('normal')}>{t('Standard costs')}</button>
        <button aria-pressed={cost==='stress'} onClick={()=>setCost('stress')}>{t('Higher costs')}</button>
        <span className="tag ms-auto">{t('Cumulative trials')} · {data.trials}</span>
      </div>
      <div className="panel-pad">
        <b className="gold">{t('Research only. No change to the paper bot.')}</b>
        {multi ? <>
          <p>{t('1D trend · 4H support and resistance · 1H momentum · 15M entry and risk')}</p>
          <p className="hint">{t('Buy and hold invests nearly 100% per asset and marks open positions without exit costs. Active rules use up to 10% per trade. Higher costs add 5 bps to both fees and slippage.')}</p>
          {shortCost!=null && shortCost>0 && longCost!=null && <p>{t('Change in execution costs from 4h to 24h')} · <b>{pct(100*(longCost/shortCost-1))}</b></p>}
        </> : <p className="hint">{t('Each strategy trades independently. A downtrend entry buys a rebound without short selling. Higher costs add 5 bps each to fees and slippage.')}</p>}
      </div>
      <div className="table-scroll"><table><thead><tr>
        {['Strategy','Closed','Net return',...(multi?['Mean hold (h)','Costs (USDT)']:['Profitable windows']),'Worst drawdown','95% interval per trade (USDT)','Excess lower bound','Both cost scenarios'].map(k=><th key={k}>{t(k)}</th>)}
      </tr></thead><tbody>{keys.map(key=>{
        const row=data.rows[key], m=row[cost]
        return <tr key={key}>
          <th>{t(rules[key])}</th><td>{m.closed}</td><td>{net(m.net)}</td>
          {multi?<><td>{m.hours==null?'—':format(m.hours,2)}</td><td>{m.cost==null?'—':format(m.cost,2)}</td></>:<td>{m.positive} / {data.folds.length}</td>}<td>{pct(m.worst)}</td>
          <td>{m.interval?m.interval.map(v=>format(v,2)).join(' … '):'—'}</td>
          <td>{m.lower===null?'—':net(m.lower)}</td>
          <td className={m.lower===null?'':row.passed?'positive':'gold'}>{m.lower===null?'—':t(row.passed?'Passed for review only':'Did not qualify')}</td>
        </tr>
      })}</tbody></table></div>
      <p className="panel-pad hint">{t('Both scenarios require 30 closes, positive return and positive lower bounds for average profit and excess return over Phase 8.')}</p>
      {multi && <p className="panel-pad hint">{t('Costs sum the average per asset across windows. Holding time uses closed trades only. Stops can exit early.')}</p>}
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t(multi?'30-day test windows':'90-day walk-forward results')}</h2><span className="hint">BTC / ETH / SOL · {t(cost==='normal'?'Standard costs':'Higher costs')}</span></div>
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
