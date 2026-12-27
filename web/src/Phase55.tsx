import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Score={n:number;accepted:number;wins:number;net:number;stress:number;perTrade:number|null}
type Calibration={brier:number;ece:number;bins:{bucket:number;n:number;pred:number;actual:number}[]}
type Report={sets:Record<string,{n:number;wins:number;coins:number;dates:number}>;results:Record<string,Score>;assets:Record<string,Record<string,Score>>;constant:Calibration;diagnostics:Record<string,{raw:Calibration;adjusted:Calibration;threshold:number}>}

export default function Phase55(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [key,choose]=useState('logistic')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase55',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x:number|null,n=2)=>x==null?'—':f(x*100,n)+'%'
 const value=(x:number|null)=><span className={x==null?'':x<0?'text-red-400':'h-up'}>{pct(x,3)}</span>
 const names:Record<string,string>={all:tr('รับทุกสัญญาณ','All signals'),logistic:'Logistic Regression',boost:'Gradient Boosting'}
 const sets:Record<string,string>={train:tr('ฝึก · 2021–22','Train · 2021–22'),calibration:tr('ปรับคะแนน · ครึ่งแรก 2023','Calibrate · H1 2023'),validation:tr('เลือกเกณฑ์ · ครึ่งหลัง 2023','Threshold · H2 2023'),test:tr('ทดสอบ · 2024–ก.ค. 2025','Test · 2024–Jul 2025')}
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const d=report?.diagnostics[key]
 const score=(s:Score)=>s.accepted?pct(s.wins/s.accepted):'—'
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">ML · 55</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('คัดกรองสัญญาณฟื้นตัว 48 เหรียญ','Rebound screening across 48 assets')}</h1>
 <p>{tr('ทดลองย้อนหลังรายวัน · ฝึกและปรับโมเดล 40 เหรียญ · แยกทดสอบ 8 เหรียญ · ไม่มีคำสั่งซื้อขาย','Daily replay · 40 development assets · 8 held-out assets · No orders')}</p></div></div>
 {!report||!d?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <div className="grid gap-3 mb-4 sm:grid-cols-2 lg:grid-cols-4">{Object.entries(report.sets).map(([k,s])=><div key={k} className="p-3 rounded-lg border border-slate-700"><div>{sets[k]}</div><strong className="block text-xl my-2">{f(s.n,0)} {tr('สัญญาณ','signals')}</strong>
 <div>{s.coins} {tr('เหรียญ','assets')} · {s.dates} {tr('วัน','days')}</div><div>{tr('กำไร / ไม่กำไร','Win / non-win')} · {s.wins} / {s.n-s.wins}</div></div>)}</div>
 <h2>{tr('ผลหลังต้นทุนบน 8 เหรียญที่กันไว้','Net results on eight held-out assets')}</h2>
 <div className="table-scroll"><table>{head([tr('วิธี','Method'),tr('เกณฑ์','Threshold'),tr('รับ / ทั้งหมด','Taken / total'),tr('ชนะ','Win rate'),tr('ต่อเทรด','Per trade'),tr('ต่อโอกาส','Per opportunity'),tr('ต่อโอกาส ×1.5','At 1.5× costs')])}
 <tbody>{Object.entries(report.results).map(([k,s])=><tr key={k}><td>{names[k]}</td><td>{k==='all'?'—':pct(report.diagnostics[k].threshold,0)}</td><td>{s.accepted} / {s.n}</td><td>{score(s)}</td><td>{value(s.perTrade)}</td><td>{value(s.net)}</td><td>{value(s.stress)}</td></tr>)}</tbody></table></div>
 <p className="gold">{tr('ต่อโอกาสนับสัญญาณที่ข้ามเป็น 0% ต่อเทรดนับเฉพาะรายการที่รับ แต่ละรายการใช้เงินเท่ากัน ตัวเลขนี้ไม่ใช่กำไรสะสมของพอร์ต','Skipped opportunities earn 0%. Per-trade means use accepted signals only. Equal-size returns are not compounded portfolio gains.')}</p>
 <p className="hint">{tr('ราคาปิดฟื้นจากวันก่อน ขณะที่ผลตอบแทน 7, 14 และ 28 วันไม่เป็นบวก เว้นหนึ่งวันเต็มหลังปิดแล้วเข้าที่ราคาเปิด ถือ 24 ชม. ต้นทุนขาละ 0.15% หรือ 0.225%','Close rises while 7, 14 and 28-day returns are nonpositive. Wait one full day before entering at open. Hold 24 hours. Costs are 0.15% or 0.225% per side.')}</p></section>
 <section className="panel panel-pad">
 <div className="flex gap-2 flex-wrap mb-3">{Object.keys(report.diagnostics).map(k=><button key={k} aria-pressed={key===k} className={key===k?'!text-emerald-300 !border-emerald-400 !bg-emerald-950':''} onClick={()=>choose(k)}>{names[k]}</button>)}</div>
 <h2>{tr('คะแนนตรงกับผลจริงแค่ไหน','How reliable are the scores?')}</h2>
 <div className="table-scroll"><table>{head([tr('ตัววัด','Metric'),tr('อัตราชนะชุดฝึกคงที่','Constant training rate'),tr('ก่อนปรับ','Raw'),tr('หลังปรับ','Calibrated')])}
 <tbody><tr><td>Brier</td>{[report.constant,d.raw,d.adjusted].map((v,i)=><td key={i}>{f(v.brier,5)}</td>)}</tr>
 <tr><td>ECE</td>{[report.constant,d.raw,d.adjusted].map((v,i)=><td key={i}>{pct(v.ece,3)}</td>)}</tr></tbody></table></div>
 <p className="hint">{tr('ทั้งสองค่ายิ่งต่ำยิ่งดี Brier วัดความคลาดเคลื่อนกำลังสอง ECE วัดช่องว่างระหว่างคะแนนและอัตราชนะจริงถ่วงตามจำนวนตัวอย่าง','Lower is better. Brier is mean squared probability error. ECE weights score-to-win-rate gaps by sample count.')}</p>
 <div className="table-scroll"><table>{head([tr('ช่วงคะแนนหลังปรับ','Calibrated band'),tr('ตัวอย่าง','Samples'),tr('คะแนนเฉลี่ย','Mean score'),tr('ชนะจริง','Observed wins')])}
 <tbody>{d.adjusted.bins.map(b=><tr key={b.bucket}><td>{10*b.bucket}–{10*(b.bucket+1)}%</td><td>{b.n}</td><td>{pct(b.pred)}</td><td>{pct(b.actual)}</td></tr>)}</tbody></table></div>
 <h2 className="mt-4">{tr('แยกตามเหรียญ','Asset breakdown')} · {names[key]}</h2>
 <div className="table-scroll"><table>{head([tr('เหรียญ','Asset'),tr('รับ / ทั้งหมด','Taken / total'),tr('ชนะ','Win rate'),tr('ต่อเทรด','Per trade'),tr('ต่อโอกาส','Per opportunity'),tr('รับทั้งหมด','All signals')])}
 <tbody>{Object.entries(report.assets).map(([symbol,a])=><tr key={symbol}><td>{symbol}</td><td>{a[key].accepted} / {a[key].n}</td><td>{score(a[key])}</td><td>{value(a[key].perTrade)}</td><td>{value(a[key].net)}</td><td>{value(a.all.net)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('หลายเหรียญอาจให้สัญญาณพร้อมกัน ตัวอย่างจึงไม่ได้เป็นอิสระทั้งหมด การทดลองนี้ใช้แท่งรายวันแยกจาก Phase 54 และยังไม่ยืนยันผลในอนาคต','Signals can cluster by date. This daily study is separate from Phase 54. Future performance remains unverified.')}</p></section>
 </>}
 </main>
}
