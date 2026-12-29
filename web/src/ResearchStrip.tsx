import {useEffect,useState} from 'react'
import {api} from './api'
import {useLocale} from './locale'
import {replay93,lastBookRecord,type BookRecord,type Research} from './research99'
import {planLabels} from './planLabels'
import {refreshDelay} from './scanExpiry'

export function useResearch(symbol:string,now:number){
 const [data,set]=useState<Research>()
 useEffect(()=>{
  const controller=new AbortController()
  let timer=0
  async function read(){
   let delay=2500
   try{
    const x=await api<Research>('/evidence99?symbol='+encodeURIComponent(symbol),{signal:controller.signal})
    const expiry=Math.min(x.valid,x.reports[98]?.valid??Infinity)
    delay=x.reports[98]?refreshDelay(expiry-Date.now(),delay):1200
    if(!controller.signal.aborted)set(x)
   }catch{if(!controller.signal.aborted)set(undefined)}
   if(!controller.signal.aborted)timer=window.setTimeout(read,delay)
  }
  if(['BTCUSDT','ETHUSDT','SOLUSDT'].includes(symbol))void read()
  return ()=>{controller.abort();clearTimeout(timer)}
 },[symbol])
 return data?.symbol===symbol&&data.valid>now?data:undefined
}

export function ResearchStrip({data,action,now}:{data?:Research;action?:string;now:number}){
 const {language,format:f,t,timestamp}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const r=data?.reports
 const [record,saveRecord]=useState<BookRecord>()
 useEffect(()=>{
  if(data)saveRecord(prev=>lastBookRecord(prev,data,Date.now()))
 },[data])
 const rows=replay93(data,action)
 const market=data?.market
 const name=market==='strong'?tr('ขึ้นแรง','Strong'):market?planLabels(tr).labels[market]:undefined
 const pct=(v:number)=>f(v*100)+'%'
 const missing=t('Unavailable')
 return <details className="panel panel-pad research99">
  <summary>BTC 24h · {name??missing} · {data?.rule??(market?tr('งดเปิดเพิ่ม','No new entry'):missing)}
   {' · '}{tr('ดูหลักฐาน 93–98','Inspect evidence 93–98')}
   {' · '}{record?tr('พอร์ต B ปิดสะสมล่าสุด ','Last recorded B exits ')+record.closed:tr('รอบันทึกพอร์ต B','Waiting for book B')}</summary>
  <p className="hint">{tr('ใช้คัดกรองความเสี่ยงของตลาดและกลยุทธ์ ผลเหล่านี้ยังไม่ยืนยันกำไรของการ์ดใหม่','Market and strategy risk filters. The new cards have no validated returns yet.')}</p>
  <div className="scan-grid">
   <div><b>93 · {tr('แผนหลัก','Daily plan')} {action}</b>
    <p>{tr('เทียบเฉพาะเหรียญและสถานะเดียวกัน ≥30 ครั้ง เรียงตามกำไรสุทธิเมื่อต้นทุนสองเท่า','Same coin and action, ≥30 closes, ranked by doubled-cost net')}</p>
    {!rows.length?missing:rows.slice(0,2).map(x=><p key={x.mode+String(x.target)}>
     {x.mode==='zone'?tr('รอโซน','Zone'):tr('เปิดถัดไป','Next open')} · {x.target?'TP'+x.target:tr('ตามแผน','Plan')} · n={x.closed} · {f(x.net)} → {f(x.stress)} USDT</p>)}</div>
   <div><b>94 · {tr('ช่วงที่ผลเป็นบวก','Positive windows')}</b>
    <p>{r?.[94]?r[94].positive+'/'+r[94].windows+(r[94].failed?tr(' · งานเดิมไม่ผ่าน',' · Study failed'):''):missing}</p></div>
   <div><b>95 · {tr('ช่วงแย่สุด / ต้นทุนสองเท่า','Worst / double costs')}</b>
    <p>{r?.[95]?pct(r[95].worst)+' / '+pct(r[95].stress)+' · DD '+pct(r[95].dd):missing}</p></div>
   <div><b>96 · {tr('ผลงานในภาวะนี้','Router in this regime')}</b>
    <p>{r?.[96]?tr('ชนะ ','Wins ')+r[96].wins+'/'+r[96].count+' · '+f(r[96].pnl)+' USDT':missing}</p>
    {data?.relative!=null&&<p>{data.relative?tr('แข็งกว่า BTC','Stronger than BTC'):tr('ไม่แข็งกว่า BTC','No relative strength vs BTC')}</p>}</div>
   <div><b>97 · {tr('ไตรมาสเก่าที่แย่สุด / ต้นทุนสองเท่า','Worst earlier quarter / double costs')}</b>
    <p>{r?.[97]?pct(r[97].normal)+' / '+pct(r[97].stress):missing}</p></div>
   <div><b>98 · {tr('พอร์ต B ทั้งพอร์ต','Whole book B')}</b>
    <p>{record?tr('กำไรที่ปิดแล้ว ','Realized ')+f(record.realized)+' USDT · '+tr('ขาดช่วง ','Gaps ')+record.gaps:missing}</p>
    {record&&<p>{tr('บันทึกล่าสุด','Last recorded')} · {timestamp(record.at)}</p>}</div>
  </div>
 </details>
}
