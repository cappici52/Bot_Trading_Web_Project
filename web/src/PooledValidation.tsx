import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'

type Row = {
  family:string; threshold?:number; closed_trades:number; net_return_pct:number
  worst_asset_drawdown_pct:number; stressed_net_return_pct?:number; excess_lower_pct?:number
  expectancy_ci?:number[]|null; eligible?:boolean; checks?:Record<string,boolean>
}
type Report = {start:number;end:number;trials:number;qualified:boolean;opened:boolean;rows:Row[]}
const names:Record<string,string> = {
  technical:'Technical baseline', technical_barrier:'Technical with time limit',
  pooled_logistic:'Logistic regression', pooled_lightgbm:'LightGBM', ensemble:'Probability average',
  legacy:'Legacy filter',
}
const checks:Record<string,string> = {
  pooled:'Legacy filter', sample:'Below 30 trades', expectancy:'Expectancy interval',
  baselines:'Baseline comparison', net:'Net return', stress:'Higher costs', drawdown:'Drawdown',
}

export function PooledValidation() {
  const {t,format}=useLocale()
  const [report,set]=useState<Report|null>()
  const [full,expand]=useState(false)
  useEffect(()=>{
    const controller = new AbortController()
    api<Report|null>('/pooled-validation',{signal:controller.signal}).then(set)
      .catch(()=>{if (!controller.signal.aborted) set(null)})
    return ()=>controller.abort()
  },[])
  const day=(ms:number)=>new Date(ms).toISOString().slice(0,10)
  const pct=(n?:number)=>n==null?'—':format(n,3)+'%'
  const visible=report?.rows.filter(row=>full || !row.checks || row.checks.sample)
  return <section className="panel">
    <div className="desk-row"><h2>{t('Pooled model validation')}</h2><span className="tag">BTC · ETH · SOL · 1h</span>
      {report && <button aria-pressed={full} onClick={()=>expand(!full)}>
        {t('Include small samples')} ({report.rows.length-(report.rows.filter(r=>!r.checks||r.checks.sample).length)})
      </button>}
    </div>
    {!report ? <p className="panel-pad hint">{t(report===null?'No matching validation report. Run the local experiment in the README.':'Loading…')}</p> : <>
      <div className="panel-pad">
        <strong className={report.qualified?'positive':'gold'}>{t(report.qualified?'Review for research':'No model qualified')}</strong>
        <span> · {t(report.opened?'Holdout accessed':'Holdout sealed')} · {t('Cumulative trials')} {report.trials}</span>
        <p className="hint">{day(report.start)} – {day(report.end-1)} UTC · {t('Three forward folds using hourly BUY signals. Independent of Live Scan and the paper bot.')}</p>
      </div>
      <div className="table-scroll"><table>
        <thead><tr>{['Model','Cutoff','Closed','Net return','Higher costs','Worst drawdown','Excess lower bound','Expectancy interval (95%)','Failed checks']
          .map(k=><th key={k}>{t(k)}</th>)}</tr></thead>
        <tbody>{visible?.map(r=><tr key={r.family+'-'+r.threshold}>
          <th>{t(names[r.family]??r.family)}</th><td>{format(r.threshold)}</td><td>{r.closed_trades}</td>
          <td className={r.net_return_pct<0?'negative':r.net_return_pct>0?'positive':''}>{pct(r.net_return_pct)}</td>
          <td>{pct(r.stressed_net_return_pct)}</td><td>{pct(r.worst_asset_drawdown_pct)}</td>
          <td>{pct(r.excess_lower_pct)}</td><td>{r.expectancy_ci?.map(n=>format(n,3)).join(' … ')??'—'}</td>
          <td>{r.checks?Object.keys(r.checks).filter(k=>!r.checks?.[k]).map(k=>t(checks[k])).join(' · ')||t('Review for research'):'—'}</td>
        </tr>)}</tbody>
      </table></div>
      <p className="panel-pad hint">{t('Higher costs add 5 bps each to fees and slippage. Drawdown uses the worst asset and fold. Expectancy is in USDT per close. The excess bound accounts for repeated trials.')}</p>
    </>}
  </section>
}
