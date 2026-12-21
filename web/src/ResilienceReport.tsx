import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'
import { League } from './League'

const regimes={up:'Uptrend',range:'Sideways',down:'Downtrend'}
const strategies={active:'Trend allocation',passive:'Buy and hold'}
type Regime=keyof typeof regimes
type Pair=Record<keyof typeof strategies,{net:number;vol:number;drawdown:number;sharpe:number|null;cost:number;by_state:Record<Regime,number|null>}>
type Study=Pair & {
  years:(Pair & {year:number})[]
  assets:Record<string,{pnl:number;without:number}>
  after2021:number
  risk:{paths:number;loss:number;severe:number;drawdown95:number;percentiles:number[]}
}
type Report={normal:Study;stress:Study;start:number;end:number;days:Record<Regime,number>}
const day=(ms:number)=>new Date(ms).toISOString().slice(0,10)

export function ResilienceReport({halted}:{halted:boolean}){
  const {t}=useLocale()
  const [live,select]=useState(false)
  return <>
    <section className="panel">
      <div className="desk-row">
        <h2>{t('Phase 14 · Strategy resilience')}</h2>
        <button aria-pressed={!live} onClick={()=>select(false)}>{t('Historical replay')}</button>
        <button aria-pressed={live} onClick={()=>select(true)}>{t('Live forward test')}</button>
      </div>
      <p className="hint panel-pad">{t(live
        ?'These live paper portfolios use independent rules. None runs Phase 12. Their results stay separate from the replay.'
        :'Historical sensitivity check on previously studied periods. Phase 12 uses BTC signals and a BTC, ETH and SOL basket. No automatic activation.')}</p>
    </section>
    {live?<League halted={halted}/>:<Historical />}
  </>
}

function Historical(){
  const {t,format}=useLocale()
  const [data,set]=useState<Report|null>()
  const [cost,choose]=useState<'normal'|'stress'>('normal')
  useEffect(()=>{
    const controller=new AbortController()
    api<Report|null>('/resilience-audit',{signal:controller.signal})
      .then(value=>{if(!controller.signal.aborted)set(value)})
      .catch(()=>{if(!controller.signal.aborted)set(null)})
    return ()=>controller.abort()
  },[])
  if(!data)return <p className="panel panel-pad hint">{t(data===undefined?'Loading…':'No local audit. See README for the validation command.')}</p>
  const r=data[cost], risk=r.risk
  const pct=(v:number)=>format(v,2)+'%'
  const net=(v:number|null)=>v==null?'—':<span className={v>0?'positive':v<0?'negative':''}>{pct(v)}</span>
  const heads=(keys:string[])=>keys.map(k=><th key={k}>{t(k)}</th>)
  return <>
    <section className="panel">
      <div className="desk-row">
        <h2>{day(data.start)} – {day(data.end-1)} UTC</h2>
        <button aria-pressed={cost==='normal'} onClick={()=>choose('normal')}>{t('Standard costs')}</button>
        <button aria-pressed={cost==='stress'} onClick={()=>choose('stress')}>{t('Higher costs')}</button>
      </div>
      <div className="table-scroll"><table><thead><tr>
        {heads(['Strategy','Cumulative return','Worst drawdown','Annualized volatility','Sharpe','Costs (USDT)'])}
      </tr></thead><tbody>{(Object.keys(strategies) as (keyof typeof strategies)[]).map(key=>{
        const m=r[key]
        return <tr key={key}><th>{t(strategies[key])}</th><td>{net(m.net)}</td><td>{pct(m.drawdown)}</td>
          <td>{pct(m.vol)}</td><td>{m.sharpe==null?'—':format(m.sharpe,2)}</td><td>{format(m.cost,2)}</td></tr>
      })}</tbody></table></div>
      <p className="panel-pad hint">{t('Trend allocation from 2022 onward')} · {net(r.after2021)} · {t('Buy and hold matches prior 30-day volatility at each reset. Higher costs add 5 bps each to fees and slippage.')}</p>
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t('Yearly returns')}</h2></div>
      <div className="table-scroll"><table><thead><tr>{heads(['UTC','Trend allocation','Buy and hold','Trend portfolio drawdown','Buy and hold drawdown'])}</tr></thead>
        <tbody>{r.years.map(y=><tr key={y.year}><th>{y.year===2026?'2026 · 01–09':y.year}</th><td>{net(y.active.net)}</td><td>{net(y.passive.net)}</td>
          <td>{pct(y.active.drawdown)}</td><td>{pct(y.passive.drawdown)}</td></tr>)}</tbody></table></div>
      <div className="desk-row"><h2>{t('Returns by BTC trend')}</h2></div>
      <div className="table-scroll"><table><thead><tr>{heads(['Market regime','Days','Trend allocation','Buy and hold'])}</tr></thead>
        <tbody>{(Object.keys(regimes) as Regime[]).map(k=><tr key={k}><th>{t(regimes[k])}</th><td>{data.days[k]}</td>
          <td>{net(r.active.by_state[k])}</td><td>{net(r.passive.by_state[k])}</td></tr>)}</tbody></table></div>
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t('Asset concentration')}</h2></div>
      <div className="table-scroll"><table><thead><tr>{heads(['Asset','Net contribution (USDT)','Return excluding asset'])}</tr></thead>
        <tbody>{Object.entries(r.assets).map(([key,v])=><tr key={key}><th>{key}</th><td>{format(v.pnl,2)}</td><td>{net(v.without)}</td></tr>)}</tbody></table></div>
      <p className="hint panel-pad">{t('Contributions sum net cash flows across fixed 10,000 USDT windows. Exclusion reallocates equally to the remaining pair and keeps BTC as the signal.')}</p>
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t('One-year Monte Carlo')}</h2><span className="tag">{format(risk.paths,0)} · {t('Trend allocation')}</span></div>
      <div className="panel-pad">
        <dl className="sim-kpi">
          <div><dt>{t('Paths ending in loss')}</dt><dd>{pct(risk.loss)}</dd></div>
          <div><dt>{t('Paths with drawdown ≥ 30%')}</dt><dd>{pct(risk.severe)}</dd></div>
          <div><dt>{t('Drawdown P95')}</dt><dd>{pct(risk.drawdown95)}</dd></div>
          {risk.percentiles.map((v,i)=><div key={i}><dt>{t('Net return')} P{[5,50,95][i]}</dt><dd>{net(v)}</dd></div>)}
        </dl>
        <p className="hint">{t('Resampling seven-day blocks of historical net returns can miss prolonged crises. Frequencies describe simulated paths only.')}</p>
      </div>
    </section>
  </>
}
