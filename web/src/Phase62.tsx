import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Stats={n:number;wins:number;mean:number|null;pending?:number;gaps?:number;skipped?:number}
type Results=Record<string,Record<string,Record<string,Stats>>>
type EventRow={id:number;symbol:string;frame:string;method:string;signal:number;sign:number;state:string;net:number|null}
type Report={start:number;at:number;fresh:string[];paused:boolean;scans:Record<string,{n:number;last:number}>;history:Results|null;live:Results;recent:EventRow[]}
const frames=['5m','15m','1h','4h','1d']

export default function Phase62(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [r,set]=useState<Report|null>()
 useEffect(()=>{
  const c=new AbortController()
  let timer:number
  async function poll(){
   try{
    const res=await fetch('/api/phase62',{cache:'no-store',signal:AbortSignal.any([c.signal,AbortSignal.timeout(5000)])})
    if(!res.ok)throw Error()
    const data=await res.json()
    if(!c.signal.aborted)set(data)
   }catch{if(!c.signal.aborted)set(null)}
   if(!c.signal.aborted)timer=window.setTimeout(poll,3000)
  }
  poll()
  return ()=>{c.abort();clearTimeout(timer)}
 },[])

 const [side,choose]=useState('BUY')
 const date=(t:number)=>new Date(t).toLocaleString('en-GB',{timeZone:'Asia/Bangkok',hour12:false})
 const names:Record<string,string>={original:tr('โซนเดิม','Original zones'),mean:tr('กลับสู่ค่าเฉลี่ย','Mean reversion')}
 const labels:Record<string,string>={wait:tr('รอราคา','Waiting'),open:tr('เปิด','Open'),exit:tr('รอออก','Exiting'),closed:tr('ปิดแล้ว','Closed'),gap:tr('ขาดช่วง','Interrupted'),expired:tr('หมดเวลา','Expired'),rejected:tr('ไม่ผ่าน','Rejected')}
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const pct=(v:number|null)=>v==null?'—':<span className={v<0?'text-red-400':'h-up'}>{f(v*100,3)}%</span>
 const win=(x:Stats)=>x.n?f(x.wins/x.n*100,1)+'%':'—'
 const table=(data:Results,live:boolean)=><div className="table-scroll"><table>
 {head([tr('กรอบ','Frame'),tr('วิธี','Rule'),tr('ปิดผล','Closed'),tr('ชนะ','Win rate'),tr('สุทธิเฉลี่ย','Mean net'),...(live?[tr('กำลังติดตาม','Pending'),tr('ขาดช่วง','Gaps'),tr('ข้าม','Skipped')]:[])])}
 <tbody>{frames.flatMap(frame=>Object.keys(names).map(method=>{
  const x=data[frame][method][side]
  return <tr key={frame+method}><td>{frame}</td><td>{names[method]}</td><td>{x.n}</td>
   <td>{win(x)}</td><td>{pct(x.mean)}</td>{live&&<><td>{x.pending}</td><td>{x.gaps}</td><td>{x.skipped}</td></>}</tr>
 }))}</tbody></table></div>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">FORWARD · 62</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('เทียบกลยุทธ์ 5 กรอบเวลา','Five-interval strategy comparison')}</h1>
 <p>{tr('Binance Spot · จำลองแยกแต่ละสัญญาณ · ไม่มีคำสั่งซื้อขาย · เวลาไทย','Binance Spot · Independent simulations · No orders · Bangkok time')}</p></div></div>
 {!r?<p>{r===null?tr('ข้อมูลไม่พร้อม','Data unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{r.paused?tr('พักการทดลอง','Paused'):tr('ราคาเสนอสด','Fresh quotes')} · {r.fresh.length}/3</h2>
 <p>{['BTCUSDT','ETHUSDT','SOLUSDT'].map(s=><span key={s} className={r.fresh.includes(s)?'h-up me-4':'gold me-4'}>{s} {r.fresh.includes(s)?'✓':tr('ไม่พร้อม','Unavailable')}</span>)}</p>
 <p>{tr('เริ่ม','Started')} {date(r.start)} · {tr('ตรวจล่าสุด','Checked')} {date(r.at)}</p>
 <div className="grid grid-cols-2 md:grid-cols-5 gap-2 my-3">{frames.map(k=>{
 const s=r.scans[k]
 return <div key={k} className="border border-slate-700 p-3 rounded-lg"><b>{k}</b>
 <div className={s&&r.at-s.last<90000?'h-up':'gold'}>{s?.n??0} {tr('ครั้ง','scans')}</div><small>{s?date(s.last):'—'}</small></div>})}</div>
 <p className="hint">{tr('นับการตรวจข้อมูลต่อเหรียญทุกนาที สัญญาณใหม่ต้องรอแท่งที่เกี่ยวข้องปิดก่อน','Checks count each asset per minute. Signals require relevant closed bars.')}</p>
 <div className="meta-nav mt-3">{['BUY','SELL'].map(k=><button key={k} aria-pressed={side===k} onClick={()=>choose(k)}>{k}</button>)}</div>
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('ผลจำลองจากราคาสด','Forward simulation')} · {side}</h2>
 {table(r.live,true)}
 <p className="hint">{tr('ข้ามรายการหมดเวลาหรือไม่ผ่านต้นทุนและราคา แยกรายการขาดช่วงออกจากการวัดผล ขีดหมายถึงยังไม่มีผล','Expired or rejected entries are skipped. Interrupted trades are excluded. A dash indicates no result.')}</p></section>
 <section className="panel panel-pad mt-4"><h2>{tr('ย้อนหลัง เม.ย.–ก.ค. 2025','Replay Apr–Jul 2025')} · {side}</h2>
 {r.history?table(r.history,false):tr('รายงานไม่พร้อม','Report unavailable')}
 <p className="gold">{tr('ค่าเฉลี่ยต่อรายการหลังหักต้นทุนขาละ 0.15% รายการอาจซ้อนกัน ใช้ข้อมูลเดิมจาก Phase 61 ผลย้อนหลังไม่รับประกันผลในอนาคต','Mean per observation after 0.15% per side. Examples overlap and reuse Phase 61 data. Historical returns do not guarantee future results.')}</p>
 <details><summary>{tr('กฎเข้าและออก','Entry and exit rules')}</summary>
 <p>{tr('โซนเดิมใช้แท่งกลืนกิน เป้าหมาย 2R และย้ายจุดป้องกันที่ 1R กฎใหม่ใช้ราคาปิดนอกกรอบ SMA20 ± 2 ส่วนเบี่ยงเบนมาตรฐาน ออกที่ค่าเฉลี่ยเมื่อสร้างแผน ทั้งคู่หยุดขาดทุนห่าง 1 ATR หรือออกเมื่อครบ 8 ชั่วโมง SELL จำลองขาลงเท่านั้น','Original zones require engulfing, target 2R and protect at 1R. Reversion uses a close outside SMA20 ± 2 standard deviations and exits at the frozen mean. Both stop at 1 ATR or time out after 8 hours. SELL models downside only.')}</p></details></section>
 <section className="panel panel-pad mt-4"><h2>{tr('สัญญาณสดล่าสุดทั้งสองฝั่ง','Latest observations on both sides')}</h2>
 {r.recent.length?<div className="table-scroll"><table>{head([tr('เวลา','Time'),tr('เหรียญ','Asset'),tr('กรอบ','Frame'),tr('วิธี','Rule'),tr('ฝั่ง','Side'),tr('สถานะ','State'),tr('สุทธิ','Net')])}
 <tbody>{r.recent.map(x=><tr key={x.id}><td>{date(x.signal)}</td><td>{x.symbol}</td><td>{x.frame}</td><td>{names[x.method]}</td><td>{x.sign===1?'BUY':'SELL'}</td><td>{labels[x.state]}</td><td>{pct(x.net)}</td></tr>)}</tbody></table></div>:<p>{tr('ยังไม่มีสัญญาณที่เข้าเงื่อนไข','No matching signals yet')}</p>}</section>
 </>}</main>
}
