import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'

type Stats = {
  plans:number; closed:number; wins:number; losses:number; rate:number|null
  net:number|null; mean:number|null; factor:number|null; ci:[number,number]|null
  exits:Record<string,number>
}
type Report = {
  flow?:{baseline:Stats;aligned:Stats}
  summary:Stats; bands:(Stats & {low:number; high:number})[]
  states:Record<string,number>; gaps:Record<string,number>; legacy:number
}

export function Accuracy() {
  const {t,format} = useLocale()
  const [filters, set] = useState({symbol:'All',frame:'All',side:'All'})
  const [report, show] = useState<Report|null>()
  useEffect(()=>{
    const controller = new AbortController()
    let timer:number
    async function refresh() {
      try {
        const data = await api<Report>('/accuracy?'+new URLSearchParams(filters), {signal:controller.signal})
        if (!controller.signal.aborted) show(data)
      } catch { if (!controller.signal.aborted) show(null) }
      if (!controller.signal.aborted) timer=window.setTimeout(refresh,15000)
    }
    void refresh()
    return ()=>{controller.abort();clearTimeout(timer)}
  },[filters])
  const select = (field:keyof typeof filters,label:string,choices:string[]) =>
    <label className="flex gap-2 items-center">{t(label)}
      <select value={filters[field]} onChange={e=>{show(undefined);set({...filters,[field]:e.target.value})}}>
        {['All',...choices].map(k=><option key={k} value={k}>{t(k)}</option>)}
      </select>
    </label>
  const s=report?.summary
  const rate=(r:Stats)=>r.rate==null?'—':format(r.rate,1)+'%'
  const ci=(r:Stats)=>r.ci?r.ci.map(v=>format(v,4)).join(' … '):'—'
  return <>
    <div className="desk-row">
      <h2>{t('Accuracy')}</h2>
      {select('symbol','Asset',['BTCUSDT','ETHUSDT','SOLUSDT'])}
      {select('frame','TF',['15m','1h'])}
      {select('side','Side',['BUY','SELL'])}
    </div>
    {!s || !report ? <p role="status">{t(report===null?'Unavailable':'Loading…')}</p> : <>
      <section className="panel panel-pad">
        <div className="flex flex-wrap gap-2 items-center"><h2>{t('Initial score')} · {t('Uncapped')}</h2>
          <span className="tag">{t('Observation only')}</span></div>
        <p className="hint">{t('Scores freeze at first observation. Results cover only completed setups after 5m confirmation and entry checks. Scores are not probabilities.')}</p>
        <dl className="sim-kpi">{[
          ['Scored setups',s.plans],['Closed',s.closed],['Win rate',rate(s)],
          ['Realized P&L',format(s.net,4)],['Net per trade',format(s.mean,4)],['Profit factor',format(s.factor)],
        ].map(([key,value])=><div key={key}><dt>{t(String(key))}</dt><dd>{value}</dd></div>)}</dl>
        <div className="flex gap-3 flex-wrap">
          {['WAIT','READY','OPEN','EXIT','REJECTED','CANCELLED'].map(k=>
            <span className="hint" key={k}>{t(k)} <b>{report.states[k]??0}</b></span>)}
        </div>
        {!s.closed && <p className="sky">{t('No closed observations')}</p>}
        <p className="hint">{t('Unscored older plans excluded')} · {report.legacy}</p>
      </section>
      <section className="panel">
        <div className="desk-row"><h2>{t('Results by initial score')}</h2><span className="tag">USDT</span></div>
        <div className="table-scroll"><table>
          <thead><tr>{['Initial score','Scored setups','Closed','Win / flat / loss','Win rate','Realized P&L','Net per trade','Profit factor','Expectancy interval (95%)']
            .map(k=><th key={k}>{t(k)}</th>)}</tr></thead>
          <tbody>{[...report.bands,s].map(r=><tr key={'low' in r?String(r.low):'all'}>
            <th>{'high' in r && 'low' in r ? String(r.low)+'–'+String(r.high):t('All')}</th>
            <td>{r.plans}</td><td>{r.closed}</td><td>{r.wins} / {r.closed-r.wins-r.losses} / {r.losses}</td>
            <td>{rate(r)}</td><td className={r.net==null||!r.net?'':r.net>0?'positive':'negative'}>{format(r.net,4)}</td>
            <td>{format(r.mean,4)}</td><td>{format(r.factor)}</td><td>{ci(r)}</td>
          </tr>)}</tbody>
        </table></div>
        <p className="hint panel-pad">{t('Net of simulated fees, spread and slippage. Flat results excluded from win rate. Bootstrap by UTC entry day requires 30 closes across 10 days. Overlapping trades can distort estimates.')}</p>
      </section>
      {report.flow && <section className="panel">
        <div className="desk-row"><h2>{t('Flow filter comparison')}</h2><span className="tag">USDT</span></div>
        <div className="table-scroll"><table><thead><tr>
          {['Group','Scored setups','Closed','Win rate','Realized P&L','Net per trade','Expectancy interval (95%)'].map(k=><th key={k}>{t(k)}</th>)}
        </tr></thead><tbody>{[report.flow.baseline,report.flow.aligned].map((r,i)=>
          <tr key={i}><th>{t(i?'Both agree with side':'All with both readings')}</th>
            <td>{r.plans}</td><td>{r.closed}</td><td>{rate(r)}</td><td>{format(r.net,4)}</td>
            <td>{format(r.mean,4)}</td><td>{ci(r)}</td></tr>)}</tbody></table></div>
        <p className="panel-pad hint">{t('Same setups with known initial readings. The subset requires positive imbalance and delta for BUY, negative for SELL. Descriptive only.')}</p>
      </section>}
      <section className="panel panel-pad">
        <h2>{t('Exit triggers')}</h2>
        <div className="desk-row">{['TP2','SL','BE','Timeout'].map(k=><span key={k}>{t(k)} · {s.exits[k]??0}</span>)}</div>
        <h2>{t('Plans cancelled by feed gaps')}</h2>
        {Object.entries(report.gaps).map(([why,n])=><p key={why} className="hint">{t(why)} · {n}</p>)}
        {!Object.keys(report.gaps).length && <p className="hint">0</p>}
      </section>
    </>}
  </>
}
