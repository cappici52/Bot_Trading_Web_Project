import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'

type Stats={at:number;count:number;win:number|null;mean:number|null;interval:number[]|null}
type Review=Stats & {active:number;passive:number;dd:number;observed:number;regimes:number;exits:number;gaps:number;level:string;issues:string[]}
type Report={started:number;daily:Review[];days:Record<string,Review|null>;trades:Record<string,Stats|null>;
  research:{bars:number;filtered:number;baseline:number|null;candidate:number|null}}
const levels:Record<string,string>={early:'Limited evidence',developing:'Developing evidence',broader:'Broader coverage'}
const notes:Record<string,string>={
  sample:'Too few closes, exit days or market regimes.',
  gaps:'Interruptions recorded. Review missing periods.',
  behind:'Trailing buy and hold on net return.',
  negative:'Net return is below zero.',
  drawdown:'Peak drawdown reached 10% or more.',
  uncertain:'The lower confidence bound for mean profit is not positive.',
  loss:'Mean profit per closed round is not positive.',
}
export function ForwardReview({started}:{started:number}){
  const {t,format,timestamp}=useLocale()
  const [report,set]=useState<Report|null>()
  const [selected,select]=useState('latest')
  useEffect(()=>{
    const controller=new AbortController()
    let timer:number
    async function refresh(){
      try {
        const r=await api<Report|null>('/forward-review',{signal:controller.signal})
        if(!controller.signal.aborted)set(r?.started===started?r:null)
      } catch {if(!controller.signal.aborted)set(null)}
      if(!controller.signal.aborted)timer=window.setTimeout(refresh,60000)
    }
    void refresh()
    return ()=>{controller.abort();clearTimeout(timer)}
  },[started])
  if(!report?.daily.length)return <p className="panel panel-pad hint">{t(report===undefined?'Loading…':'Waiting for a review of this study.')}</p>
  const day=(at:number)=>new Date(at).toISOString().slice(0,10)
  const pct=(n:number|null)=>n==null?'—':format(n,3)+'%'
  const current=report.daily[0]
  const r=report.daily.find(row=>day(row.at)===selected)??current
  const header=(names:string[])=>names.map(k=><th key={k}>{t(k)}</th>)
  const stats=(s:Stats)=><><td>{pct(s.win)}</td><td>{format(s.mean,3)}</td>
    <td>{s.interval?s.interval.map(n=>format(n,3)).join(' … '):'—'}</td></>
  const lab=report.research
  return <>
    <section className="panel">
      <div className="desk-row">
        <h2>{t('Daily review')}</h2>
        <select aria-label={t('Review date')} value={selected} onChange={e=>select(e.target.value)}>
          <option value="latest">{t('Latest review')}</option>
          {report.daily.map(d=><option key={day(d.at)} value={day(d.at)}>{day(d.at)} UTC</option>)}
        </select>
        <span className="tag gold">{t(levels[r.level])}</span>
        <span className="hint ms-auto">{timestamp(r.at)}</span>
      </div>
      <div className="panel-pad">
        <dl className="sim-kpi">
          <div><dt>{t('Closed rounds')}</dt><dd>{r.count}</dd></div>
          <div><dt>{t('Exit days')}</dt><dd>{r.exits}</dd></div>
          <div><dt>{t('Market regimes')}</dt><dd>{r.regimes} / 3</dd></div>
          <div><dt>{t('Win rate')}</dt><dd>{pct(r.win)}</dd></div>
          <div><dt>{t('Worst drawdown')}</dt><dd>{pct(r.dd)}</dd></div>
          <div><dt>{t('Recorded interruptions')}</dt><dd>{r.gaps}</dd></div>
        </dl>
        <p>{t('Trend allocation')} {pct(r.active)} · {t('Buy and hold')} {pct(r.passive)}</p>
        {r.issues.map(issue=><p className="gold" key={issue}>{t(notes[issue])}</p>)}
        <p className="hint">{t('Cumulative through the selected date. Coverage measures sample variety, not future accuracy.')}</p>
      </div>
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t('Review milestones')}</h2>
        <span className="hint">{t('Observed days')} · {current.observed} · {t('Closed rounds')} · {current.count}</span>
      </div>
      <div className="table-scroll"><table><thead><tr>
        {header(['Days','Time','Trend allocation','Buy and hold','Worst drawdown','Closed rounds','Evidence coverage'])}
      </tr></thead><tbody>{Object.entries(report.days).map(([key,v])=><tr key={key}><th>{key}</th>
        {v?<><td>{timestamp(v.at)}</td><td>{pct(v.active)}</td><td>{pct(v.passive)}</td><td>{pct(v.dd)}</td>
          <td>{v.count}</td><td>{t(levels[v.level])}</td></>:<td colSpan={6}>{t('Awaiting milestone')}</td>}
      </tr>)}</tbody></table></div>
      <div className="table-scroll"><table><thead><tr>
        {header(['Closed rounds','Time','Win rate','Net per trade','95% interval per trade (USDT)'])}
      </tr></thead><tbody>{Object.entries(report.trades).map(([key,v])=><tr key={key}><th>{key}</th>
        {v?<><td>{timestamp(v.at)}</td>{stats(v)}</>:<td colSpan={4}>{t('Awaiting milestone')}</td>}
      </tr>)}</tbody></table></div>
      <p className="hint panel-pad">{t('Each full exit per asset counts once for the trend portfolio. Day checks require elapsed time and observations. The original 90-day finish stays locked.')}</p>
    </section>
    <section className="panel">
      <div className="desk-row"><h2>{t('Parallel research')}</h2><span className="tag">{t('No orders')}</span></div>
      <div className="panel-pad">
        <p>{t('Test holding cash when EMA10 and EMA30 differ by less than 1%. Both replays use closed 4h bars after the recorded decisions.')}</p>
        {lab.bars?<p>{t('Reference replay')} {pct(lab.baseline)} · {t('EMA filter')} {pct(lab.candidate)} · {t('Filtered bars')} {lab.filtered} / {lab.bars}</p>
          :<p className="hint">{t('Waiting for complete 4h history after the first decision.')}</p>}
      </div>
    </section>
  </>
}
