import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Score={net:number;stress:number;dd:number;cost:number;wins:number;saved:number;missed:number;rescued:number;large:number;lost:number;cash:number;edge:number;halves:number[];failed:string[]}
type Report={pick:string;passed:boolean;panels:Record<string,{n:number;coverage:number;scores:Record<string,Score>}>}

export default function Phase78(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,choose]=useState('test'),[rule,select]=useState('')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study78.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!report)return <main className="workspace">{report===null?tr('ยังไม่มีรายงาน โปรดรัน python -m server.phase78','Report unavailable. Run python -m server.phase78'):'…'}</main>
 const periods:Record<string,string>={dev:tr('เลือกกฎ 2024','Selection 2024'),test:tr('ประเมิน ม.ค.–ก.ค. 2025','Evaluation Jan–Jul 2025'),repeat:'05 Jan 2021 – 31 Mar 2022',q2:'Q2 2022',q322:'Q3 2022',q422:'Q4 2022',q123:'Q1 2023',q323:'Q3 2023',q4:'Q4 2023'}
 const labels:Record<string,string>={original:'Phase 74',even:tr('เลื่อนจุดหยุดมาคุ้มทุน','Break-even'),trail:tr('เลื่อนตามยอด 5%','5% trailing'),partial:tr('ขายครึ่งหนึ่งที่ +3%','Half at +3%'),atr:'3 × ATR',decay:tr('ลดระยะหยุดตามเวลา','Time decay')}
 const gates:Record<string,string>={coverage:tr('ข้อมูล ≥99% และจำแนกตลาดครบ','≥99% coverage and complete regimes'),count:tr('อย่างน้อย 50 เทรด','≥50 trades'),dates:tr('อย่างน้อย 20 วันเข้า','≥20 dates'),dd:tr('ขาดทุนสูงสุด ≤30%','Drawdown ≤30%'),halves:tr('บวกทั้งสองครึ่ง','Positive halves'),stress:tr('บวกเมื่อต้นทุนสูง','Positive under stress'),cash:tr('ขอบล่างเทียบเงินสดบวก','Positive lower bound vs cash'),edge:tr('ขอบล่างเทียบ Phase 74 บวก','Positive lower bound vs Phase 74')}
 const {panels,pick}=report,p=panels[period],key=rule||pick,s=p.scores[key]
 const pct=(n:number)=><span className={n<0?'h-down':n>0?'h-up':''}>{f(n*100,2)}%</span>
 const head=(a:string[])=><thead><tr>{a.map(k=><th key={k}>{k}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">78 · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 <a className="h-up" href={routes[79]}>Phase 79 ↗</a>
 <a className="h-up" href={routes[77]}>Phase 77 ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('ทดสอบวิธีรักษากำไร','Profit protection')}</h1>
 <p>BTC · ETH · SOL · {tr('ทุนจำลอง 10,000 USDT ต่อช่วง ใช้ข้อมูลที่เคยวิจัยแล้ว ไม่มีคำสั่งสด','10,000 simulated USDT per period. Reused research data. No live orders.')}</p></div></div>
 <section className="panel panel-pad">
 <h2 className={report.passed?'h-up':'gold'}>{labels[pick]} · {report.passed?tr('ผ่านเกณฑ์ย้อนหลัง','Historical gates passed'):tr('ยังไม่ผ่านเกณฑ์ย้อนหลัง','Historical gates not met')}</h2>
 <p>{tr('เลือกจาก 5 กฎใหม่ด้วยผลสุทธิปี 2024 ที่ต้นทุน 1.5 เท่า ล็อกก่อนประเมินปี 2025 อีก 7 ช่วงใช้ตรวจเสริม','Selected among five alternatives by 2024 net at 1.5× costs. Frozen before 2025 evaluation. Seven other windows are diagnostic.')}</p>
 <div className="meta-nav my-4">{Object.entries(periods).map(([k,v])=><button key={k} aria-pressed={k===period} onClick={()=>choose(k)}>{v}</button>)}</div>
 <div className="table-scroll"><table>{head([tr('กฎขาย','Exit'),tr('ชนะ / เข้า','Wins / entries'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','1.5× costs'),tr('ขาดทุนสูงสุด','Drawdown'),tr('ต้นทุน USDT','Costs USDT')])}
 <tbody>{Object.entries(p.scores).map(([k,v])=><tr key={k} className={key===k?'h-selected':''}>
 <td><button aria-pressed={key===k} onClick={()=>select(k)}>{labels[k]}</button>{k===pick?' ★':''}</td><td>{v.wins}/{p.n}</td><td>{pct(v.net)}</td><td>{pct(v.stress)}</td><td>{f(100*v.dd,2)}%</td><td>{f(v.cost,2)}</td></tr>)}</tbody></table></div>
 <p className="hint">★ {tr('กฎที่ล็อกไว้ เลือกชื่อกฎเพื่อดูผลโดยไม่เปลี่ยนกฎที่ล็อก','Frozen choice. Inspect any rule without changing the selection.')}</p>
 <details><summary>{tr('วิธีขายและเกณฑ์','Rules and gates')}</summary>
 <p>{tr('คงจุดหยุดเดิมถ้ามี ถือไม่เกิน 7 วัน เมื่อขึ้น 3% กฎคุ้มทุนจะเลื่อนจุดหยุดให้ครอบคลุมต้นทุนตั้งแต่นาทีถัดไป ส่วนกฎแบ่งขายจะขายครึ่งหนึ่งที่เป้า อีกสามแบบตามยอดราคา 5% ตามยอดห่าง 3 เท่าของ ATR รายชั่วโมง 14 แท่งก่อนเข้า หรือลดระยะหยุดจาก 5% เป็น 1% ตามเวลา','Retain any original stop. Hold up to seven days. At +3%, break-even covers costs from the next minute. Partial sells half at target. Other rules trail 5%, trail three times the entry ATR from 14 closed hourly bars, or tighten from 5% to 1% over time.')}</p>
 <p>{tr('ใช้ยอดถึงนาทีก่อนหน้า หากแตะสองระดับในนาทีเดียวให้หยุดก่อน ราคากระโดดอาจทำให้ขาดทุน ค่าธรรมเนียม 0.10% ราคาคลาดเคลื่อน 0.05% ต่อข้าง','Use prior highs. Stop first on ambiguous bars. Gaps can cause losses. Fees 0.10% and slippage 0.05% each side.')}</p>
 <p>{Object.values(gates).join(' · ')}</p></details></section>
 <section className="panel panel-pad mt-4"><h2>{labels[key]} · {periods[period]}</h2>
 {key!=='original'&&<><div className="table-scroll"><table>{head([tr('เลิกขาดทุน (ครั้ง)','Losses rescued'),tr('ส่วนที่ดีขึ้น','Improvement'),tr('ส่วนที่เสียไป','Shortfall'),tr('เสียไปจากผู้ชนะเดิม ≥10%','Missed on ≥10% winners')])}
 <tbody><tr><td>{s.rescued}</td><td className="h-up">{f(s.saved,2)}</td><td className="h-down">{f(s.missed,2)}</td><td>{f(s.lost,2)} ({s.large})</td></tr></tbody></table></div>
 <p className="hint">{tr('เทียบรายเทรดเป็น USDT ด้วยเงินเข้าเดิม จึงไม่รวมผลจากการทบต้น ตัวเลขในวงเล็บคือจำนวนเทรด','USDT at original trade budgets, excluding subsequent resizing. Parentheses show trade counts.')}</p>
 <p>{tr('ขอบล่างเมื่อต้นทุนสูง เทียบเงินสด / Phase 74','Stressed lower bounds vs cash / Phase 74')} · {pct(s.cash)} / {pct(s.edge)}</p>
 <p className="gold">{tr('เกณฑ์ที่ไม่ผ่าน','Unmet gates')} · {s.failed.map(k=>gates[k]).join(' · ')||'—'}</p></>}
 <p>{tr('ครึ่งแรก / ครึ่งหลัง','First / second half')} · {pct(s.halves[0])} / {pct(s.halves[1])}</p>
 <p className="hint">{tr('สุ่มช่วง 14 วันแบบจับคู่ 20,000 ครั้ง หางล่าง 0.05/28','20,000 paired 14-day bootstrap draws at 0.05/28')}</p>
 </section></main>
}
