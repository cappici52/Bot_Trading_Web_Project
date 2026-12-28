import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Mode='fixed'|'walk'
type Maybe=number|null
type Details={auc:Maybe;error:Maybe;kept:number;hits:number;avg:Maybe}
type Sample=Record<Mode,Details>&{n:number;big:number;shift:number[]|null}
type Portfolio={n:number;dates:number;net:number;dd:number;cost:number;stress:number}
type Panel=Sample&{months:(Sample&{month:string;train:number;cut:number})[];groups:Record<string,Sample>;portfolios:Record<string,Portfolio>;bounds:Record<string,number>;failed:string[]}
type Report={panels:Record<string,Panel>;rate:number;correlation:Record<Mode,Maybe>;passed:boolean}

export default function Phase80(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,choose]=useState('test'),[mode,select]=useState<Mode>('walk')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study80.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!report)return <main className="workspace">{report===null?tr('ยังไม่มีรายงาน โปรดรัน python -m server.phase80','Report unavailable. Run python -m server.phase80'):'…'}</main>
 const periods:Record<string,string>={dev:'2024',test:tr('ม.ค.–ก.ค. 2025','Jan–Jul 2025')}
 const label:Record<string,string>={original:'Phase 74',fixed:tr('คงที่ · Phase 79','Fixed · Phase 79'),walk:tr('ฝึกใหม่รายเดือน','Monthly refit'),up:tr('ขาขึ้น','Up'),flat:tr('ไซด์เวย์','Sideways'),down:tr('ขาลง','Down'),missing:tr('ข้อมูลไม่ครบ','Missing'),cash:tr('เงินสด','Cash')}
 const gates:Record<string,string>={auc:'AUC > 0.5',lift:tr('สัดส่วนกำไรก้อนใหญ่เพิ่ม','Higher large-win share'),coverage:tr('ครบ ≥99% และไม่มีสัญญาณขาด','≥99% coverage and complete signals'),count:tr('≥50 เทรด','≥50 trades'),dates:tr('เข้า ≥20 วัน','≥20 dates'),halves:tr('บวกทั้งสองครึ่ง','Positive halves'),stress:tr('บวกเมื่อต้นทุนสูง','Positive stressed return'),dd:tr('ขาดทุนสูงสุด ≤30%','Drawdown ≤30%')}
 const fields=[tr('เหรียญ 24 ชม.','Asset 24h'),tr('ปริมาณสัมพัทธ์','Relative volume'),tr('ความผันผวน','Volatility'),'BTC 24h',tr('แรงซื้อ BTC','BTC buy share')]
 const {panels,correlation}=report,p=panels[period]
 const num=(n?:Maybe,d=3)=>n==null?'—':f(n,d)
 const pct=(n:Maybe)=>n==null?'—':f(100*n,2)+'%'
 const head=(a:string[])=><thead><tr>{a.map(k=><th key={k}>{k}</th>)}</tr></thead>
 const drift=(s:Sample)=>s.shift?num(s.shift.reduce((a,v)=>a+Math.abs(v),0)/s.shift.length):'—'
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">80 · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 <a className="h-up" href={routes[81]}>Phase 81 ↗</a>
 <a className="h-up" href={routes[79]}>Phase 79 ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('ฝึกใหม่ทุกเดือนช่วยได้แค่ไหน','Does monthly retraining help?')}</h1>
 <p>BTC · ETH · SOL · {tr('เริ่มช่วงละ 10,000 USDT จำลอง ใช้ข้อมูลเดิม ไม่มีคำสั่งสด','10,000 simulated USDT per window. Reused data. No live orders.')}</p></div></div>
 <section className="panel panel-pad">
 <h2 className={report.passed?'h-up':'gold'}>{report.passed?tr('ผ่านเกณฑ์ย้อนหลัง','Historical gates passed'):tr('การฝึกใหม่ยังไม่ผ่านเกณฑ์ครบสองช่วง','Monthly refit did not pass both periods')}</h2>
 <div className="meta-nav my-3">{Object.entries(periods).map(([k,v])=><button key={k} aria-pressed={period===k} onClick={()=>choose(k)}>{v}</button>)}</div>
 <div className="table-scroll"><table>{head([tr('พอร์ต','Portfolio'),tr('เทรด / วันเข้า','Trades / entry dates'),'AUC',tr('สุทธิ','Net'),tr('สุทธิที่ต้นทุน ×1.5','Net at 1.5× costs'),tr('ขาดทุนสูงสุด','Drawdown'),tr('ต้นทุน USDT','Costs USDT')])}
 <tbody>{Object.entries(p.portfolios).map(([k,v])=><tr key={k} className={k===mode?'h-selected':''}>
 <td>{k==='original'?label[k]:<button aria-pressed={k===mode} onClick={()=>select(k as Mode)}>{label[k]}</button>}</td>
 <td>{v.n} / {v.dates}</td><td>{k==='original'?'—':num(p[k as Mode].auc)}</td><td>{pct(v.net)}</td><td>{pct(v.stress)}</td><td>{pct(v.dd)}</td><td>{num(v.cost,2)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('เลือกชื่อโมเดลเพื่อดูผลด้านล่าง AUC วัดการจัดอันดับเทรดกำไรสุทธิเกิน 10% เทียบรายการอื่น ค่า 0.5 เท่ากับสุ่ม','Choose a model for details below. AUC ranks net wins above 10% against other trades. Chance is 0.5.')}</p>
 <p>{tr('ขอบล่างของพอร์ตฝึกใหม่เมื่อต้นทุนสูง ต้องบวกทุกข้อ','Refit stressed lower bounds must all be positive')} · {Object.entries(p.bounds).map(([k,v])=>label[k]+' '+pct(v)).join(' · ')}</p>
 <p className="gold">{tr('เกณฑ์ที่พอร์ตฝึกใหม่ไม่ผ่าน','Unmet refit gates')} · {p.failed.map(k=>gates[k]??(tr('ขอบล่างเทียบ ','Bound vs ')+label[k])).join(' · ')||'—'}</p>
 <details><summary>{tr('วิธีประเมิน','Evaluation method')}</summary>
 <p>{tr('โมเดลคงที่ฝึกถึงปี 2023 อีกโมเดลฝึกใหม่ต้นเดือน UTC ด้วยประวัติสะสมที่ครบ 7 วันก่อนต้นเดือนเท่านั้น ปรับมาตรฐานและเกณฑ์มัธยฐานจากชุดฝึกแต่ละรอบ ใช้ทางออกเดิมทั้งคู่ สุ่มแบบจับคู่ช่วง 14 วัน 20,000 ครั้ง หางล่าง 0.05/28','The fixed model trains through 2023. Each UTC month the other model refits scaling, logistic weights and the median threshold using only seven-day outcomes completed before that month. Same exits. 20,000 paired 14-day bootstrap draws at 0.05/28.')}</p></details>
 </section>
 <section className="panel panel-pad mt-4"><h2>{tr('สภาพตลาด','Market regime')} · {label[mode]} · {periods[period]}</h2>
 <p>{tr('ใช้ราคาปิดรายวัน BTC ล่าสุดเทียบ 7 วันก่อน ตั้งแต่ +3% เป็นขาขึ้น ตั้งแต่ −3% ลงไปเป็นขาลง ที่เหลือเป็นไซด์เวย์ ใช้แยกผลเท่านั้น','BTC over seven completed UTC days. Up at +3% or more, down at −3% or less, otherwise sideways. Diagnostic only.')}</p>
 <div className="table-scroll"><table>{head([tr('ตลาด','Regime'),tr('โอกาส','Signals'),tr('ผ่าน','Kept'),tr('เก็บกำไร >10% ได้','Large wins kept'),'AUC',tr('สุทธิเฉลี่ยต่อเทรดที่ผ่าน','Mean net per kept trade')])}
 <tbody>{Object.entries(p.groups).map(([k,g])=><tr key={k}><td>{label[k]}</td><td>{g.n}</td><td>{g[mode].kept}</td><td>{g.big?g[mode].hits+'/'+g.big:'—'}</td><td>{num(g[mode].auc)}</td><td>{pct(g[mode].avg)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('กลุ่มเล็กอาจผันผวนมาก หากไม่มีผลลัพธ์ครบสองกลุ่มจะคำนวณ AUC ไม่ได้','Small groups are noisy. AUC requires both outcome classes.')}</p></section>
 <section className="panel panel-pad mt-4"><h2>{tr('ข้อมูลเปลี่ยนไปแค่ไหน','Feature drift')} · {label[mode]}</h2>
 <p>{tr('ค่าเฉลี่ยต่างจากชุดฝึกเดิมกี่ส่วนเบี่ยงเบนมาตรฐาน','Mean shifts in original training standard deviations')}</p>
 <div className="table-scroll"><table>{head(fields)}<tbody><tr>{fields.map((k,i)=><td key={k}>{num(p.shift?.[i])}</td>)}</tr></tbody></table></div>
 <p>{tr('สหสัมพันธ์ระหว่างการเปลี่ยนแปลงกับความผิดพลาดส่วนเกินทั้ง 19 เดือน','Correlation between drift and excess error across 19 months')} · {num(correlation[mode])}</p>
 <p className="hint">{tr('การเปลี่ยนแปลงใช้ค่าเฉลี่ยของขนาดส่วนต่างทั้ง 5 ตัว ความผิดพลาดส่วนเกินคือ Brier score ลบค่าของโมเดลที่ใช้สัดส่วนกำไรก้อนใหญ่ชุดฝึกคงที่','Drift averages the five absolute shifts. Excess error subtracts the Brier score of the constant training rate')} ({pct(report.rate)}) · {tr('ค่าติดลบของความผิดพลาดส่วนเกินดีกว่าค่าคงที่ สหสัมพันธ์ไม่ยืนยันสาเหตุ','Negative excess error beats the constant. Correlation cannot establish causation.')}</p>
 <div className="table-scroll"><table>{head([tr('เดือน UTC','Month UTC'),tr('ชุดฝึก','Train'),tr('ผ่าน / ทั้งหมด','Kept / total'),tr('เก็บกำไร >10% ได้','Large wins kept'),'AUC',tr('การเปลี่ยนแปลง','Drift'),tr('ผิดพลาดส่วนเกิน','Excess error')])}
 <tbody>{p.months.map(m=><tr key={m.month}><td>{m.month}</td><td>{mode==='walk'?m.train:panels.dev.months[0].train}</td><td>{m[mode].kept}/{m.n}</td><td>{m.big?m[mode].hits+'/'+m.big:'—'}</td><td>{num(m[mode].auc)}</td><td>{drift(m)}</td><td>{num(m[mode].error,4)}</td></tr>)}</tbody></table></div>
 </section></main>
}
