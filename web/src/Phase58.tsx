import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Score={n:number;active:number;wins:number;net:number;stress:number;dd:number}
type Top={names:string[];share:number|null;withoutOne:number;withoutThree:number}
type Panel={filters:Record<string,Score>;profiles:Record<string,Record<string,number|null>>;coins:Top;weeks:Top}
type Report={panels:Record<string,Panel>}

export default function Phase58(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [key,choose]=useState('check')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase58',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x:number|null,n=2)=>x==null?'—':f(x*100,n)+'%'
 const value=(x:number|null)=><span className={x==null?'':x<0?'text-red-400':'h-up'}>{pct(x,3)}</span>
 const panel=report?.panels[key]
 const titles:Record<string,string>={early:'2020–03/2021 · 12',screen:'2022–2023 · 24',check:'2024–07/2025 · 24'}
 const names:Record<string,string>={original:tr('กฎเดิม','Original'),pause:tr('ข้ามเมื่อปิดลดลง 3 วันติด','Skip three consecutive declines'),bounce:tr('ปิดเหนือกึ่งกลางกรอบราคา','Close above daily midpoint')}
 const features:Record<string,string>={day:tr('ผลตอบแทน 1 วัน','1-day return'),week:tr('ผลตอบแทน 7 วัน','7-day return'),btcWeek:tr('BTC ย้อนหลัง 7 วัน','BTC 7-day return'),volatility:tr('ความผันผวนรายวัน 14 วัน','14-day daily volatility'),location:tr('ราคาปิดในกรอบต่ำสุดถึงสูงสุด','Close location in daily range'),falling:tr('สัดส่วนที่ปิดลดลง 3 วันติด','Share with three declines')}
 const head=(labels:string[])=><thead><tr>{labels.map(x=><th key={x}>{x}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">REVERSION · 58</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('เจาะลึกการกลับสู่ค่าเฉลี่ย','Mean reversion diagnostics')}</h1>
 <p>{tr('จำลองย้อนหลังจาก Binance Spot · ถือ 7 วัน · ไม่มีคำสั่งซื้อขาย','Binance Spot historical replay · 7-day holds · No orders')}</p></div></div>
 {!report||!panel?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <div className="flex gap-2 flex-wrap my-4">{Object.entries(titles).map(([k,title])=>
 <button key={k} aria-pressed={k===key} className={k===key?'active':''} onClick={()=>choose(k)}>{title} {tr('เหรียญ','assets')}</button>)}</div>
 <h2>{tr('ตัวกรองช่วยลดการขาดทุนไหม','Do the filters reduce drawdown?')} · {titles[key]} {tr('เหรียญ','assets')}</h2>
 <div className="table-scroll"><table>{head([tr('วิธี','Rule'),tr('เทรด','Trades'),tr('สัปดาห์เข้า','Active weeks'),tr('ชนะ','Win rate'),tr('สุทธิสะสม','Cumulative net'),tr('ต้นทุน ×1.5','Costs ×1.5'),tr('ขาดทุนสูงสุด','Max DD')])}
 <tbody>{Object.entries(panel.filters).map(([k,r])=><tr key={k}><td>{names[k]}</td><td>{r.n}</td><td>{r.active}</td><td>{r.n?pct(r.wins/r.n):'—'}</td><td>{value(r.net)}</td><td>{value(r.stress)}</td><td>{pct(r.dd)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ทดสอบแต่ละกฎแยกกันเมื่อราคาปิดวันอาทิตย์ UTC ต่ำกว่า SMA20 ลบ 2 ส่วนเบี่ยงเบนมาตรฐาน ซื้อและขายที่ราคาเปิดวันอังคารห่างกัน 7 วัน ต้นทุนขาละ 0.15% หรือ 0.225% แบ่งเงินเท่ากัน ส่วนที่ข้ามถือเงินสด วัดขาดทุนรายสัปดาห์','Filters tested separately on Sunday UTC closes below SMA20 minus two standard deviations. Tuesday open to next Tuesday open. Costs of 0.15% or 0.225% per side. Equal slots, skipped slots in cash. Weekly drawdown.')}</p></section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('กฎเดิมพึ่งกำไรจากที่ไหน','Where original profits came from')}</h2>
 <div className="table-scroll"><table>{head([tr('กลุ่ม','Group'),tr('อันดับสูงสุด 3 รายการ','Top three'),tr('ส่วนแบ่งกำไรฝั่งบวก','Positive share'),tr('สุทธิเมื่อตัดอันดับ 1','Net excluding best'),tr('สุทธิเมื่อตัด 3 อันดับ','Net excluding top three')])}
 <tbody>{(['weeks','coins'] as const).map(k=>{const t=panel[k];return <tr key={k}><td>{k==='weeks'?tr('วันเข้า UTC','Entry UTC'):tr('เหรียญ','Assets')}</td><td>{t.names.join(' · ')||'—'}</td><td>{pct(t.share)}</td><td>{value(t.withoutOne)}</td><td>{value(t.withoutThree)}</td></tr>})}</tbody></table></div>
 <p className="hint">{tr('จัดอันดับตามกำไรสะสมเป็นเงิน คิดสัดส่วนจากกลุ่มที่ทำกำไรเท่านั้น เมื่อตัดออกให้ถือเงินสดแล้วคำนวณผลทบต้นใหม่ การจัดอันดับนี้ใช้ข้อมูลหลังจบการทดลอง','Ranked by monetary contribution. Shares use only positive groups. Omitted slots stay in cash and returns are compounded again. Rankings use hindsight.')}</p></section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('ค่าเฉลี่ยก่อนเข้าตามกฎเดิม','Original entries · mean pre-entry features')}</h2>
 <div className="table-scroll"><table>{head([tr('ตัวแปร','Feature'),tr('กำไร','Win')+' · '+panel.filters.original.wins,tr('ไม่กำไร','Non-win')+' · '+(panel.filters.original.n-panel.filters.original.wins)])}
 <tbody>{Object.entries(features).map(([k,label])=><tr key={k}><td>{label}</td><td>{pct(panel.profiles['1'][k])}</td><td>{pct(panel.profiles['0'][k])}</td></tr>)}</tbody></table></div>
 <p className="gold">{tr('ข้อมูลเดิมจาก Phase 57 หลายเทรดเกิดพร้อมกัน ความแตกต่างของค่าเฉลี่ยยังยืนยันผลในอนาคตไม่ได้ เตรียมข้อมูลแล้ว ยังไม่ได้ฝึกโมเดล','Previously reviewed Phase 57 data. Trades cluster in time. Mean differences do not establish predictive power. Dataset prepared, no model trained.')}</p>
 </section></>}</main>
}
