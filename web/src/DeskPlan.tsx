import {useEffect,useState} from 'react'
import {dailyPlan,queueWindow} from './daily92'
import {remaining,refreshDelay} from './scanExpiry'
import {Details} from './Phase92'
import {planLabels} from './planLabels'
import {useLocale} from './locale'
import type {Report} from './Planner35'

const origin='http://127.0.0.1:8798'
type Snapshot=Pick<Report,'at'|'paused'|'symbols'|'scans'|'queue'>
type View={plan?:ReturnType<typeof dailyPlan>;status:'waiting'|'paused'|'unsupported'|'offline'|'live'}

export function useDeskPlan(symbol:string,disabled=false){
 const [view,set]=useState<View>({status:'waiting'})
 useEffect(()=>{
  if(disabled)return
  const controller=new AbortController()
  let timer=0,expiry=0
  const waiting=()=>set({status:'waiting'})
  async function read(){
   let delay=1400
   const started=Date.now(),tick=performance.now()
   try{
    const response=await fetch('/api/desk-plan',{cache:'no-store',signal:controller.signal})
    if(!response.ok)throw Error()
    const x:Snapshot=await response.json()
    if(controller.signal.aborted)return
    clearTimeout(expiry)
    if(!x.symbols.includes(symbol))return set({status:'unsupported'})
    if(x.paused)return set({status:'paused'})
    const plan=dailyPlan(x,symbol)
    const elapsed=Math.max(performance.now()-tick,Date.now()-Math.min(started,x.at))
    const ttl=plan?Math.min(remaining(plan.scan,x.at,elapsed),queueWindow(plan.item,x.at+elapsed)):0
    if(!plan||!(ttl>0)){delay=500;return waiting()}
    delay=refreshDelay(ttl,delay)
    set({plan,status:'live'})
    expiry=window.setTimeout(waiting,Math.ceil(ttl))
   }catch{
    clearTimeout(expiry)
    if(!controller.signal.aborted)set({status:'offline'})
   }finally{
    if(!controller.signal.aborted)timer=window.setTimeout(read,delay)
   }
  }
  void read()
  return ()=>{controller.abort();clearTimeout(timer);clearTimeout(expiry)}
 },[symbol,disabled])
 return view
}

export function DeskPlan({symbol,plan,status,show}:ReturnType<typeof useDeskPlan>&{symbol:string;show:()=>void}){
 const {language}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const {labels,guidance}=planLabels(tr)
 return <section aria-labelledby="daily-heading" className="scanner">
  <div className="desk-row">
   <h2 id="daily-heading">{tr('แผนวันนี้','Daily plan')} · {symbol}</h2>
   <span className="tag">Phase 92 · {tr('จำลองเท่านั้น','Paper only')}</span>
   <div className="desk-tools">
    {plan&&<button onClick={show}>{tr('ดูระดับบนกราฟ','Show chart levels')} ↑</button>}
    <a href={origin+'/?phase92'} target="_blank" rel="noreferrer">{tr('แผนทุกเหรียญและสถิติ','All plans & evidence')} ↗</a>
   </div>
  </div>
  {plan?<Details row={plan} labels={labels} guidance={guidance}
    status={plan.state==='preview'?tr('ตัวอย่างเท่านั้น','Preview only'):labels[plan.state]}/>:
   <p className="panel panel-pad" role="status">{status==='paused'?tr('พักการติดตามอยู่','Observer paused'):
    status==='unsupported'?tr('ยังไม่รองรับสินทรัพย์นี้','Asset unavailable'):
    status==='offline'?tr('เชื่อมต่อแผนที่พอร์ต 8798 ไม่ได้ กำลังลองใหม่','Planner on port 8798 unavailable. Retrying…'):
    tr('รอราคาสดและแผนที่ยังไม่หมดอายุ','Waiting for a fresh quote and a valid plan.')}</p>}
 </section>
}
