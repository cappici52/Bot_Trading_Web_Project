import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Score={n:number;active:number;wins:number;net:number;stress:number;dd:number;threshold:number|null;brier:number;lower:number;edge:number;failed:string[]}
type SetStats={n:number;coins:number;weeks:number;peak:number;clustered:number;coverage:number;corr:number|null}
type Report={assets:string[];sets:Record<string,SetStats>;results:Record<string,Score>}

export default function Phase59(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase59',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x:number|null,n=2)=>x==null?'—':f(x*100,n)+'%'
 const value=(x:number|null)=><span className={x==null?'':x<0?'text-red-400':'h-up'}>{pct(x,3)}</span>
 const names:Record<string,string>={all:tr('รับทุกสัญญาณ','All signals'),logistic:'Logistic Regression',boost:'Gradient Boosting'}
 const titles:Record<string,string>={train:tr('ฝึก · 2019–22','Train · 2019–22'),validation:tr('เลือกเกณฑ์ · 2023','Tune · 2023'),test:tr('ตรวจผล · 2024–ก.ค. 2025','Test · 2024–Jul 2025')}
 const gates:Record<string,string>={
  data:tr('ข้อมูล ≥90%','Coverage ≥90%'),count:tr('≥50 เทรด','≥50 entries'),
  halves:tr('บวกทั้งสองครึ่ง','Both halves positive'),stress:tr('บวกเมื่อต้นทุนสูง','Positive under stress'),
  benchmark:tr('ชนะรับทุกสัญญาณทั้งสองต้นทุน','Beat all signals at both costs'),
  drawdown:'DD ≤30%',cashCI:tr('ขอบล่างเทียบเงินสด >0','Lower bound vs cash >0'),
  edgeCI:tr('ขอบล่างเทียบรับทุกสัญญาณ >0','Lower bound vs all signals >0')
 }
 const head=(labels:string[])=><thead><tr>{labels.map(x=><th key={x}>{x}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">ML · 59</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('ML กรองสัญญาณกลับสู่ค่าเฉลี่ย','Weekly mean reversion with ML')}</h1>
 <p>{tr('จำลองย้อนหลังจาก Binance Spot · ถือ 7 วัน · ไม่มีคำสั่งซื้อขาย','Binance Spot historical replay · 7-day holds · No orders')}</p></div></div>
 {!report?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{tr('ผลบน 24 เหรียญที่กันไว้ · 2024–ก.ค. 2025','24 held-out assets · 2024–Jul 2025')}</h2>
 <p>{report.assets.map(x=>x.replace(/USDT$/,'')).join(' · ')}</p>
 <div className="table-scroll"><table>{head([tr('วิธี','Method'),tr('เกณฑ์','Threshold'),tr('เทรด','Trades'),tr('สัปดาห์เข้า','Active weeks'),tr('ชนะ','Win rate'),tr('สุทธิสะสม','Net return'),tr('ต้นทุน ×1.5','Costs ×1.5'),tr('ขาดทุนสูงสุด','Max DD'),'Brier'])}
 <tbody>{Object.entries(report.results).map(([k,r])=><tr key={k}><td>{names[k]}</td><td>{r.threshold==null?'—':f(r.threshold,2)}</td><td>{r.n}</td><td>{r.active}</td><td>{r.n?pct(r.wins/r.n):'—'}</td><td>{value(r.net)}</td><td>{value(r.stress)}</td><td>{pct(r.dd)}</td><td>{f(r.brier,4)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ใช้กฎเดิมจาก Phase 58 ข้ามแล้วถือเงินสด ต้นทุนขาละ 0.15% หรือ 0.225% วัดการขาดทุนรายสัปดาห์ Brier ยิ่งต่ำยิ่งดี คำนวณจากทุกสัญญาณ โดยเทียบกับอัตราชนะชุดฝึกแบบคงที่','Phase 58 rule with skipped slots in cash. Costs per side 0.15% or 0.225%. Weekly drawdown. Lower Brier is better, measured on all signals against a constant training win rate.')}</p></section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('เกณฑ์ที่ยังไม่ผ่าน','Unmet criteria')}</h2>
 <div className="table-scroll"><table>{head([tr('โมเดล','Model'),tr('ขอบล่างเทียบเงินสด','Lower vs cash'),tr('ขอบล่างเทียบกฎเดิม','Lower vs original'),tr('ยังไม่ผ่าน','Unmet')])}
 <tbody>{Object.entries(report.results).filter(([k])=>k!=='all').map(([k,r])=><tr key={k}><td>{names[k]}</td><td>{value(r.lower)}</td><td>{value(r.edge)}</td><td style={{whiteSpace:'normal',minWidth:220}}>{r.failed.map(x=>gates[x]).join(' · ')||tr('ผ่าน','Passed')}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ขอบล่างของส่วนต่างเฉลี่ยรายสัปดาห์ สุ่มซ้ำช่วงละ 4 สัปดาห์ 10,000 รอบ ปรับสำหรับ 4 การเปรียบเทียบ','Lower bounds on weekly mean differences using 10,000 four-week block resamples adjusted for four comparisons.')}</p>
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('สัญญาณกระจุกตัวแค่ไหน','Signal clustering')}</h2>
 <div className="table-scroll"><table>{head([tr('ชุด','Set'),tr('เหรียญมีสัญญาณ','Assets signaling'),tr('สัญญาณ','Signals'),tr('สัปดาห์เข้า','Weeks'),tr('มากสุดต่อสัปดาห์','Peak per week'),tr('เกิดพร้อมเหรียญอื่น','Clustered'),tr('สหสัมพันธ์','Correlation'),tr('ข้อมูลครบ','Coverage')])}
 <tbody>{Object.entries(report.sets).map(([k,r])=><tr key={k}><td>{titles[k]}</td><td>{r.coins}</td><td>{r.n}</td><td>{r.weeks}</td><td>{r.peak}</td><td>{pct(r.clustered)}</td><td>{r.corr==null?'—':f(r.corr,3)}</td><td>{pct(r.coverage)}</td></tr>)}</tbody></table></div>
 <p>{tr('สหสัมพันธ์เฉลี่ยของการเกิดสัญญาณรายคู่ในสัปดาห์เดียวกัน ใช้คู่ที่มีข้อมูลร่วมอย่างน้อย 20 สัปดาห์ ให้น้ำหนักรวมเท่ากันต่อสัปดาห์ที่มีสัญญาณตอนฝึก','Mean pairwise correlation of weekly signal flags with at least 20 shared weeks. Each active training week gets equal total weight.')}</p>
 <p className="gold">{tr('เหรียญตรวจผลแยกจากชุดฝึก แต่เคยศึกษาช่วงเวลานี้กับเหรียญอื่นแล้ว ผลย้อนหลังไม่ยืนยันกำไรในอนาคต','Test assets are disjoint, but these dates were studied on other assets. Historical results do not guarantee future returns.')}</p>
 </section></>}</main>
}
