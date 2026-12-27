import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Score={n:number;wins:number;net:number;stress:number;dd:number;first:number;second:number;lower:number;edge:number;failed:string[]}
type Panel={assets:string[];weeks:number;coverage:number;scores:Record<string,Score>}
type Report={dev:Panel;test:Panel;passed:string[]}

export default function Phase56(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [key,choose]=useState<'test'|'dev'>('test')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase56',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x:number|null,n=2)=>x==null?'—':f(x*100,n)+'%'
 const value=(x:number|null)=><span className={x==null?'':x<0?'text-red-400':'h-up'}>{pct(x,3)}</span>
 const panel=report?.[key]
 const names:Record<string,string>={
  all:tr('ซื้อทุกสัปดาห์','Unfiltered'),trend:tr('ตามแนวโน้ม','Trend following'),
  breakout:tr('ทะลุแนวต้าน','Breakout'),revert:tr('กลับสู่ค่าเฉลี่ย','Mean reversion'),
  relative:tr('แข็งกว่า BTC','Relative strength vs BTC'),volatility:tr('ทะลุกรอบ ATR','Volatility breakout'),
  multi:tr('ยืนยันหลายกรอบเวลา','Multi-timeframe')
 }
 const rules:Record<string,string>={
  trend:'Close > SMA20 > SMA60',breakout:tr('ปิดเหนือจุดสูงสุด 20 วันก่อนหน้า','Close above prior 20-day high'),
  revert:'Close < SMA20 − 2σ',relative:tr('ผลตอบแทน 28 วันเป็นบวกและสูงกว่า BTC','Positive 28-day return above BTC'),
  volatility:tr('ปิดสูงกว่าปิดวันก่อนเกิน 1.5 ATR14 ของวันก่อน','Close above previous close by more than 1.5 prior ATR14'),
  multi:tr('ปิดเหนือ SMA20 วันและ SMA10 สัปดาห์','Close above 20-day and 10-week SMAs')
 }
 const gates:Record<string,string>={
  data:tr('ข้อมูล ≥90%','Coverage ≥90%'),count:tr('≥50 เทรด','≥50 entries'),
  halves:tr('บวกทั้งสองครึ่ง','Both halves positive'),stress:tr('บวกเมื่อต้นทุนสูง','Positive under stress'),
  benchmark:tr('ชนะซื้อทุกสัปดาห์ทั้งสองต้นทุน','Beat unfiltered at both costs'),
  drawdown:'DD ≤30%',cashCI:tr('ขอบล่างเทียบเงินสด >0','Lower bound vs cash >0'),
  edgeCI:tr('ขอบล่างเทียบซื้อทุกสัปดาห์ >0','Lower bound vs unfiltered >0')
 }
 const head=(labels:string[])=><thead><tr>{labels.map(x=><th key={x}>{x}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">WEEKLY · 56</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('เทียบ 6 กลยุทธ์รายสัปดาห์','Six weekly strategies')}</h1>
 <p>{tr('จำลองย้อนหลังจาก Binance Spot · ถือ 7 วัน · ไม่มีคำสั่งซื้อขาย','Binance Spot historical replay · 7-day holds · No orders')}</p></div></div>
 {!report||!panel?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{tr('ผ่านทั้งสองชุด','Passed both panels')} · {report.passed.length}/6 {report.passed.map(k=>names[k]).join(', ')}</h2>
 <div className="flex gap-2 flex-wrap my-4">{(['dev','test'] as const).map(k=>
 <button key={k} aria-pressed={k===key} className={k===key?'active':''} onClick={()=>choose(k)}>
 {k==='dev'?tr('คัดกรอง 40 เหรียญ · เม.ย. 2021–2023','Screen 40 · Apr 2021–2023'):tr('ตรวจซ้ำ 8 เหรียญ · 2024–ก.ค. 2025','Test 8 · 2024–Jul 2025')}</button>)}</div>
 <p>{panel.weeks} {tr('สัปดาห์ · ข้อมูลครบ','weeks · Coverage')} {pct(panel.coverage)} · {panel.assets.map(x=>x.replace(/USDT$/,'')).join(', ')}</p>
 <div className="table-scroll"><table>{head([tr('วิธี','Strategy'),tr('เทรด','Entries'),tr('ชนะ','Win rate'),tr('สุทธิสะสม','Cumulative net'),tr('ต้นทุน ×1.5','Costs ×1.5'),tr('ขาดทุนสูงสุด','Max DD'),tr('ครึ่งแรก','First half'),tr('ครึ่งหลัง','Second half')])}
 <tbody>{Object.entries(panel.scores).map(([k,s])=><tr key={k}><td>{names[k]}</td><td>{s.n}</td><td>{s.n?pct(s.wins/s.n):'—'}</td><td>{value(s.net)}</td><td>{value(s.stress)}</td><td>{pct(s.dd)}</td><td>{value(s.first)}</td><td>{value(s.second)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ใช้แท่งปิดวันอาทิตย์ UTC เข้าและออกที่ราคาเปิดวันอังคาร แบ่งเงินเท่ากันทุกเหรียญ ส่วนที่ข้ามถือเงินสด หักต้นทุนขาละ 0.15% หรือ 0.225% วัดการขาดทุนจากยอดสูงสุดทุกสัปดาห์ จึงอาจพลาดการร่วงระหว่างสัปดาห์','Sunday UTC close. Tuesday open to Tuesday open. Equal slots with skipped slots in cash. Costs of 0.15% or 0.225% each side. Weekly drawdown can miss intraweek losses.')}</p></section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('เกณฑ์ที่ยังไม่ผ่านในชุดนี้','Unmet criteria in this panel')}</h2>
 <p>{tr('ขอบล่างของผลตอบแทนเฉลี่ยต่อสัปดาห์ จากการสุ่มซ้ำทีละ 4 สัปดาห์ 10,000 ครั้ง ปรับสำหรับ 24 การเปรียบเทียบ','Lower bounds on weekly mean differences using 10,000 four-week block resamples adjusted for 24 comparisons.')}</p>
 <div className="table-scroll"><table>{head([tr('วิธี','Strategy'),tr('เทียบเงินสด','vs cash'),tr('เทียบซื้อทุกสัปดาห์','vs unfiltered'),tr('ยังไม่ผ่าน','Unmet')])}
 <tbody>{Object.keys(rules).map(k=>{const s=panel.scores[k];return <tr key={k}><td>{names[k]}</td><td>{value(s.lower)}</td><td>{value(s.edge)}</td><td style={{whiteSpace:'normal',minWidth:220}}>{s.failed.map(x=>gates[x]).join(' · ')||tr('ผ่านชุดนี้','Panel passed')}</td></tr>})}</tbody></table></div>
 <details><summary>{tr('กฎเข้าซื้อและเกณฑ์ทั้งหมด','Entry rules and all criteria')}</summary>
 {Object.entries(rules).map(([k,r])=><p key={k}><b>{names[k]}</b> · {r}</p>)}<p>{Object.values(gates).join(' · ')}</p></details>
 <p className="gold">{tr('ชุดตรวจซ้ำเปลี่ยนทั้งเหรียญและเวลา ผลย้อนหลังไม่รับประกันกำไร','Both assets and dates change in the test panel. Historical returns do not guarantee profits.')}</p>
 </section></>}</main>
}
