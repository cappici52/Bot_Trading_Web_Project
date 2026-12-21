import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'

type Gap={start:number;end:number;moves:Record<string,number[]>}
type Signal={at:number;previous:number|null;target:number|null;actual:number|null}
type Report={started:number;at:number;total:number;missing:number;pending:number;recovered:number;gaps:Gap[];signals:Signal[]}

export function GapRecovery({started}:{started:number}){
  const {t,format,timestamp}=useLocale()
  const [data,set]=useState<Report|null>(null)
  useEffect(()=>{
    const controller=new AbortController()
    let timer:number
    async function refresh(){
      try {
        const r=await api<Report|null>('/gap-recovery',{signal:controller.signal})
        if(!controller.signal.aborted)set(r?.started===started?r:null)
      } catch {if(!controller.signal.aborted)set(null)}
      if(!controller.signal.aborted)timer=window.setTimeout(refresh,60000)
    }
    void refresh()
    return ()=>{controller.abort();clearTimeout(timer)}
  },[started])
  const r=data?.started===started?data:null
  const pct=(n:number|null)=>n==null?'—':format(n*100,2)+'%'
  const symbols=['BTCUSDT','ETHUSDT','SOLUSDT']
  return <section className="panel">
    <div className="desk-row"><h2>{t('Automatic data recovery')}</h2>
      <span className="tag">{t('Historical analysis only')}</span>
      {r&&<span className="hint ms-auto">{timestamp(r.at)}</span>}
    </div>
    {!r?<p className="panel-pad hint">{t('Waiting for a recovery report')}</p>:<>
      <div className="panel-pad">
        {Date.now()-r.at>180000&&<p className="gold">{t('Last report is stale')}</p>}
        <dl className="sim-kpi">
          <div><dt>{t('Live minutes covered')}</dt><dd>{pct(r.total?1-r.missing/r.total:null)}</dd></div>
          <div><dt>{t('Missing minutes')}</dt><dd>{r.missing} / {r.total}</dd></div>
          <div><dt>{t('Minutes recovered for research')}</dt><dd>{r.recovered} / {r.missing}</dd></div>
          <div><dt>{t('Awaiting live data')}</dt><dd>{r.pending}</dd></div>
        </dl>
        {!!r.total&&!r.missing&&<p>{t('All completed minutes have live records.')}</p>}
        <p className="hint">{t('Missing minutes stay missing in the forward test. Only closed Binance candles for all three assets count as recovered.')}</p>
      </div>
      {!!r.gaps.length&&<details className="panel-pad" open>
        <summary>{t('View interruptions')} ({r.gaps.length})</summary>
        <p className="hint">{t('Low / high / final change from the first missing minute’s open. Incomplete history is unavailable.')}</p>
        <div className="table-scroll"><table><thead><tr><th>{t('Gap start')}</th><th>{t('Resumed')}</th>
          {symbols.map(s=><th key={s}>{s}</th>)}</tr></thead><tbody>
          {r.gaps.slice().reverse().map(g=><tr key={g.start}><td>{timestamp(g.start)}</td><td>{timestamp(g.end)}</td>
            {symbols.map(s=><td key={s}>{g.moves[s]?.map(n=>format(n,2)+'%').join(' / ')??'—'}</td>)}</tr>)}
        </tbody></table></div>
        {!r.signals.length?<p>{t('No scheduled decision in these gaps.')}</p>:<>
          <p className="hint">{t('The BTC trend sets the basket target at 01:00 UTC. Changes indicate potential rebalancing only. No retroactive orders or profits.')}</p>
          <div className="table-scroll"><table><thead><tr>
            {['Scheduled review','Last recorded target','Estimated target','Actual decision'].map(k=><th key={k}>{t(k)}</th>)}
          </tr></thead><tbody>{r.signals.slice().reverse().map(s=><tr key={s.at}>
            <td>{timestamp(s.at)}</td><td>{pct(s.previous)}</td><td>{pct(s.target)}</td>
            <td>{s.actual?timestamp(s.actual):t('No record')}</td></tr>)}</tbody></table></div>
        </>}
      </details>}
    </>}
  </section>
}
