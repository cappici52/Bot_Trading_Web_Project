import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'
import { names } from './League'
import { WalkForwardReport } from './WalkForwardReport'
import { AllocationReport } from './AllocationReport'
import { SidewaysReport } from './SidewaysReport'
import { ResilienceReport } from './ResilienceReport'

const dimensions = {
  symbol:'Asset', reason:'Exit trigger', regime:'Market regime', session:'Entry time (Bangkok)', duration:'Holding period',
}
const rules:Record<string,string> = {
  original:'Technical baseline', delay:'Delay buy by 1h', tight:'Fixed + trailing 1.5%',
  wide:'Fixed + trailing 3%', trend:'Trend gate', trend_cooldown:'Trend + 12h spacing',
  trend_cooldown_and_cost_floor:'Trend + 12h + ATR cost floor',
}
type Totals={count:number; wins:number; gross:number; fees:number; friction:number; net:number; flipped:number; mean:number|null}
type Result={total:Totals; groups:Record<string,(Totals & {name:string})[]>}
type Metrics={net_pct:number; worst:number; closed:number; better:number; lower:number|null}
type Run={rule:string; normal:Metrics; stress:Metrics; results:Result}
type History={start:number;end:number;trials:number;runs:Run[]}
type Live=Result & {open:number}
type Sample={normal_count:number;stress_count:number;normal:number|null;stress:number|null;allow:boolean}
type Outcome={closed:number;net:number;worst:number;interval:number[]|null;lower:number|null}
type Forward={start:number;end:number;trials:number;passed:boolean;estimates:Record<string,Sample>;
  rows:Record<string,{signals:number;normal:Outcome;stress:Outcome}>}
const labels:Record<string,string>={original:'Technical baseline',previous:'Phase 8 · Trend + spacing + ATR',filtered:'Phase 9 · Net expectancy'}
const day=(time:number)=>new Date(time).toISOString().slice(0,10)

export function LossAudit({halted}:{halted:boolean}) {
  const {t,format}=useLocale()
  const [source,select]=useState('history')
  const walkForward=['regimes','timeframes','allocation','sideways','resilience'].includes(source)
  const [group,groupBy]=useState('symbol')
  const [rule,choose]=useState('original')
  const [data,set]=useState<History|Live|Forward|null>()
  useEffect(()=>{
    if(walkForward)return
    const controller=new AbortController()
    let timer:number
    async function refresh(){
      try {
        const value=await api<History|Live|Forward|null>(source==='forward'?'/entry-audit':'/loss-audit?role='+source,{signal:controller.signal})
        if(!controller.signal.aborted) set(value)
      } catch {if(!controller.signal.aborted)set(null)}
      if(!controller.signal.aborted && source!=='history' && source!=='forward')timer=window.setTimeout(refresh,15000)
    }
    void refresh()
    return ()=>{controller.abort();clearTimeout(timer)}
  },[source,walkForward])
  const history=data && 'runs' in data?data:null
  const forward=data && 'estimates' in data?data:null
  const active=history?.runs.find(r=>r.rule===rule)
  const live=data && 'open' in data?data:null
  const result=active?.results??live
  const total=result?.total
  const pct=(n:number|null)=>n==null?'—':format(n,3)+'%'
  const tone=(n:number)=>n===0?'':n>0?'positive':'negative'
  const columns=(keys:string[])=>keys.map(k=><th key={k}>{t(k)}</th>)
  return <>
    <section className="panel">
      <div className="desk-row">
        <h2>{t('Loss analysis')}</h2>
        <select aria-label={t('Report source')} value={source} onChange={e=>{set(undefined);select(e.target.value)}}>
          <option value="history">{t('Historical validation')} · 1h</option>
          <option value="forward">{t('Phase 9 · Entry filter')} · 1h</option>
          <option value="regimes">{t('Phase 10 · Regime strategies')} · 1h</option>
          <option value="timeframes">{t('Phase 11 · Multiple timeframes')} · 15m</option>
          <option value="allocation">{t('Phase 12 · Portfolio allocation')}</option>
          <option value="sideways">{t('Phase 13 · Sideways markets')}</option>
          <option value="resilience">{t('Phase 14 · Strategy resilience')}</option>
          {Object.entries(names).map(([id,label])=><option key={id} value={id}>{id} · {t(label)}</option>)}
        </select>
        {history && <span className="hint">{day(history.start)} – {day(history.end-1)} UTC · BTC / ETH / SOL</span>}
        {forward && <span className="hint">{new Date(forward.start).toISOString().slice(0,16).replace('T',' ')} – {day(forward.end-1)} 23:59 UTC · BTC / ETH / SOL</span>}
        {live && <span className="tag">{t('Live simulation')} · {t('Open positions')} {live.open}</span>}
      </div>
      {history && <div className="desk-row">
        <select aria-label={t('Rule under review')} value={rule} onChange={e=>choose(e.target.value)}>
          {history.runs.map(r=><option key={r.rule} value={r.rule}>{t(rules[r.rule])}</option>)}
        </select>
        <span className="hint">{t('Closed rounds across three folds. These totals are separate from the live league.')}</span>
      </div>}
      {walkForward?null:forward ? <div className="panel-pad">
        <b className={forward.passed?'positive':'gold'}>{t(forward.passed?'Passed for review only':'Did not qualify')}</b>
        <p className="hint">{t('Research only. No change to the paper bot.')} · {t('Cumulative trials')} {forward.trials}</p>
        {!forward.rows.filtered.normal.closed && <p>{t('No closed trades. Win rate and expectancy cannot be measured.')}</p>}
      </div> : <div className="panel-pad">
        {!total?.count ? <p className="hint">{t(data===undefined?'Loading…':!data?
          source==='history'||source==='forward'?'No local audit. See README for the validation command.':'Unavailable':'No closed observations')}</p> : <>
          <dl className="sim-kpi">
            <div><dt>{t('Closed')}</dt><dd>{total.count}</dd></div>
            <div><dt>{t('Before costs')}</dt><dd className={tone(total.gross)}>{format(total.gross)}</dd></div>
            <div><dt>{t('Fees')}</dt><dd>{format(total.fees)}</dd></div>
            <div><dt>{t('Spread + slip')}</dt><dd>{format(total.friction)}</dd></div>
            <div><dt>{t('Realized P&L')}</dt><dd className={tone(total.net)}>{format(total.net)} USDT</dd></div>
            <div><dt>{t('Net per trade')}</dt><dd>{format(total.mean)}</dd></div>
          </dl>
          <p className="hint">{t('Profitable before costs, flat or negative after costs')} · <b className="gold">{total.flipped} / {total.count}</b></p>
        </>}
      </div>}
    </section>
    {source==='sideways' && <SidewaysReport />}
    {source==='resilience' && <ResilienceReport halted={halted} />}
    {source==='allocation' && <AllocationReport />}
    {(source==='regimes'||source==='timeframes') && <WalkForwardReport key={source} multi={source==='timeframes'} />}
    {forward && <>
      <section className="panel">
        <div className="desk-row"><h2>{t('Out-of-sample comparison')}</h2></div>
        <div className="table-scroll"><table><thead><tr>
          {columns(['Strategy','BUY signals','Closed','Net return','Higher costs','Worst drawdown','Excess lower bound'])}
        </tr></thead><tbody>{Object.entries(forward.rows).map(([key,r])=><tr key={key}>
          <th>{t(labels[key])}</th><td>{r.signals}</td><td>{r.normal.closed}</td>
          <td className={tone(r.normal.net)}>{pct(r.normal.net)}</td><td className={tone(r.stress.net)}>{pct(r.stress.net)}</td>
          <td>{pct(r.normal.worst)}</td><td>{pct(r.normal.lower)}</td>
        </tr>)}</tbody></table></div>
        <p className="hint panel-pad">{t('Signals are not fills.')} {t('Higher costs add 5 bps each to fees and slippage. The lower bound compares Phase 9 with Phase 8 at normal costs.')}</p>
      </section>
      <section className="panel">
        <div className="desk-row"><h2>{t('Training results by trend strength')}</h2><span className="hint">2025-12-01 – 2026-09-30 UTC</span></div>
        <div className="table-scroll"><table><thead><tr>
          {columns(['Market regime','Closed','Net per trade','Closed at higher costs','Higher costs','Entry decision'])}
        </tr></thead><tbody>{Object.entries(forward.estimates).map(([key,r])=><tr key={key}>
          <th>{key}</th><td>{r.normal_count}</td>
          <td>{r.normal==null?'—':pct(r.normal/100)}</td><td>{r.stress_count}</td>
          <td>{r.stress==null?'—':pct(r.stress/100)}</td>
          <td className={r.allow?'positive':'gold'}>{t(r.allow?'BUY eligible':Math.min(r.normal_count,r.stress_count)<30?'Too few trades':'Non-positive average')}</td>
        </tr>)}</tbody></table></div>
        <p className="hint panel-pad">{t('Each ADX group needs 30 closed trades and positive average net returns under both cost assumptions. Exits are unchanged.')}</p>
      </section>
    </>}
    {result && !!total?.count && <section className="panel">
      <div className="desk-row">{Object.entries(dimensions).map(([id,label])=>
        <button key={id} aria-pressed={group===id} onClick={()=>groupBy(id)}>{t(label)}</button>)}
        <span className="tag ms-auto">USDT</span>
      </div>
      <div className="table-scroll"><table><thead><tr>
        {columns([dimensions[group as keyof typeof dimensions],'Closed','Win rate','Before costs','Fees','Spread + slip','Realized P&L','Net per trade'])}
      </tr></thead><tbody>{result.groups[group].map(g=><tr key={g.name}>
        <th>{t(g.name)}</th><td>{g.count}</td><td>{format(100*g.wins/g.count,1)}%</td>
        <td>{format(g.gross)}</td><td>{format(g.fees)}</td><td>{format(g.friction)}</td>
        <td className={tone(g.net)}>{format(g.net)}</td><td>{format(g.mean)}</td>
      </tr>)}</tbody></table></div>
      <p className="hint panel-pad">{t('Grouping describes past trades. A losing group alone does not justify blocking it.')}</p>
    </section>}
    {history && <section className="panel">
      <div className="desk-row"><h2>{t('Rule comparison')}</h2><span className="hint">{t('Cumulative trials')} · {history.trials}</span></div>
      <div className="table-scroll"><table><thead><tr>
        {columns(['Strategy','Closed','Net return','Higher costs','Worst drawdown','Better folds','Excess lower bound'])}
      </tr></thead><tbody>{history.runs.map(r=><tr key={r.rule} className={rule===r.rule?'desk-active':''}>
        <th><button className="sky" onClick={()=>choose(r.rule)}>{t(rules[r.rule])}</button></th>
        <td>{r.normal.closed}</td><td className={tone(r.normal.net_pct)}>{pct(r.normal.net_pct)}</td>
        <td className={tone(r.stress.net_pct)}>{pct(r.stress.net_pct)}</td><td>{pct(r.normal.worst)}</td>
        <td>{r.rule==='original'?'—':r.normal.better+' / 3'}</td><td>{pct(r.normal.lower)}</td>
      </tr>)}</tbody></table></div>
      <p className="hint panel-pad">{t('Returns include open marks. Stress adds 5 bps each to fees and slippage. The lower bound compares normal returns to baseline after repeated trials. No rule is activated.')}</p>
    </section>}
  </>
}
