import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Score={closed:number;net:number;stress:number;dd:number;level?:number;missing?:string[];wins:number;accepted:number;offers:number;costs:number}
type Report={threshold:number;tiers:(Score&{symbol:string;method:string})[];folds:{year:number;n:number}[];results:Record<string,Record<string,Score>>}

export default function Phase54(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [asset,select]=useState('BTCUSDT')
 const [method,choose]=useState('price')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase54',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x:number)=>f(x*100,2)+'%'
 const levels=[tr('รอหลักฐาน','Pending'),tr('ทดลอง','Trial'),tr('ผู้สมัคร','Candidate'),tr('ผ่านการประเมิน','Validated')]
 const names:Record<string,string>={price:tr('ดูราคา','Price only'),confirmed:tr('ยืนยันปริมาณและแรงซื้อ','Volume and flow'),logistic:'Logistic Regression',boost:'Gradient Boosting'}
 const reasons:Record<string,string>={count:tr('ยังไม่ครบ 10 ช่วง','Under 10 windows'),candidateCount:tr('ยังไม่ครบ 30 ช่วง','Under 30 windows'),reviewCount:tr('ยังไม่ครบ 100 ช่วง','Under 100 windows'),net:tr('สุทธิไม่เป็นบวก','Nonpositive net'),risk:tr('ลดลงจากยอดมากขึ้น','Deeper drawdown'),edge:tr('ยังไม่ชนะตัวเทียบ','No net edge'),stress:tr('ไม่ผ่านต้นทุนสูง','Stress hurdle missed'),bound:tr('หลักฐานทางสถิติไม่พอ','Insufficient statistical evidence'),forward:tr('ยังไม่มีผลตลาดสดที่ผ่าน','No passing forward study')}
 const coin=(x:string)=>x.replace('USDT','')
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const button=(active:boolean)=>active?'!text-emerald-300 !border-emerald-400 !bg-emerald-950':''
 const tier=(s:Score)=>s.level==null?tr('ตัวเทียบ','Baseline'):<span className={s.level?'h-up':'gold'}>{levels[s.level]}</span>
 const reason=(s:Score)=>s.missing?.map(k=>reasons[k]).join(' · ')
 const scores=report?.results[asset]
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">ML · 54</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('โมเดลช่วยเลือกจังหวะซื้อกลับได้ไหม','Can models filter re-entry signals?')}</h1>
 <p>{tr('ทดสอบย้อนหลัง · ทุนจำลอง 10,000 USDT · ไม่มีการส่งคำสั่ง','Historical replay · 10,000 USDT simulated · No orders')}</p></div></div>
 {!report||!scores?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad"><h2>{tr('ฝึกจากอดีต ทดสอบปีถัดไป','Walk-forward evaluation')}</h2>
 <div className="grid gap-3 my-3 sm:grid-cols-3">{report.folds.map(x=><div className="p-3 rounded-lg border border-slate-700" key={x.year}><strong className="text-xl">{x.year}</strong><p>{tr('ตัวอย่างฝึก','Training windows')} · {x.n}</p></div>)}</div>
 <p>{tr('กฎราคาของ Phase 53 เสนอจังหวะซื้อกลับ โมเดลรับเมื่อคะแนนถึง','Phase 53 price rule proposes re-entry. Accept at a score of')} {pct(report.threshold)} · {tr('คะแนนยังไม่ใช่โอกาสกำไรที่ยืนยันแล้ว','Scores are not calibrated profit probabilities')}</p>
 <div className="table-scroll"><table>{head([tr('เหรียญ','Coin'),names.price,names.logistic,names.boost])}
 <tbody>{Object.entries(report.results).map(([symbol,r])=><tr key={symbol}><td><button className={button(symbol===asset)} onClick={()=>select(symbol)}>{coin(symbol)}</button></td>
 {['price','logistic','boost'].map(k=><td key={k} className={r[k].net>r.price.net?'h-up':''}>{pct(r[k].net)}</td>)}</tr>)}</tbody></table></div>
 <p className="hint">{tr('สุทธิสะสมหลังต้นทุน สีเขียวคือสูงกว่ากฎราคา เลือกเหรียญเพื่อดูรายละเอียด · ม.ค. 2023–ก.ค. 2025 ยกเว้น ONT และ RVN เริ่ม ก.ค. 2023 · XRP และ LTC ใช้ฝึกเท่านั้น','Compounded net returns. Green beats price only. Select a coin for details. Jan 2023–Jul 2025, ONT and RVN start Jul 2023. XRP and LTC are training only.')}</p></section>
 <section className="panel panel-pad"><h2>{coin(asset)} · {tr('ผลการคัดกรอง','Filter results')}</h2>
 <div className="table-scroll"><table>{head([tr('วิธี','Method'),tr('รับ / เสนอ','Accepted / offered'),tr('ชนะ / ช่วงครบ','Wins / complete'),tr('สุทธิ','Net'),tr('ต้นทุน USDT','Costs USDT'),tr('สุทธิที่ต้นทุน ×1.5','Net at 1.5× cost'),tr('ลดลงสูงสุด','Max drawdown'),tr('ระดับ','Tier')])}
 <tbody>{Object.entries(scores).map(([k,s])=><tr key={k}><td>{names[k]}</td><td>{s.accepted} / {s.offers}</td><td>{s.wins} / {s.closed}</td><td>{pct(s.net)}</td><td>{f(s.costs,2)}</td><td>{pct(s.stress)}</td><td>{pct(s.dd)}</td><td>{tier(s)}</td></tr>)}</tbody></table></div>
 {['logistic','boost'].map(k=><p key={k}>{names[k]} · {reason(scores[k])}</p>)}
 <p className="hint">{tr('นับชนะเฉพาะช่วงซื้อกลับที่จบแล้ว ผลสุทธิรวมทั้งพอร์ต จังหวะที่ข้ามไม่ได้เปิดซ้ำในขาลงเดียวกัน','Wins refer to complete early windows. Net return covers the whole portfolio. A rejected signal is skipped for that downtrend.')}</p></section>
 <section className="panel panel-pad"><h2>{tr('จัดระดับกฎ Phase 53 รายเหรียญ','Phase 53 rule tiers by coin')}</h2>
 <p>{tr('ใช้ช่วงเดิมเต็มชุดเทียบ Phase 52 จึงต่างจากช่วงทดสอบโมเดลด้านบน','Original full periods vs Phase 52. These differ from the model test periods above.')}</p>
 <div className="my-3 flex flex-wrap gap-2">{['price','confirmed'].map(k=><button key={k} className={button(k===method)} onClick={()=>choose(k)}>{names[k]}</button>)}</div>
 <div className="table-scroll"><table>{head([tr('เหรียญ','Coin'),tr('ช่วงครบ','Complete'),tr('สุทธิ','Net'),tr('ลดลงสูงสุด','Max drawdown'),tr('ระดับ','Tier'),tr('สิ่งที่ยังขาด','Next hurdles')])}
 <tbody>{report.tiers.filter(s=>s.method===method).map(s=><tr key={s.symbol}><td>{coin(s.symbol)}</td><td>{s.closed}</td><td>{pct(s.net)}</td><td>{pct(s.dd)}</td><td>{tier(s)}</td><td>{reason(s)}</td></tr>)}</tbody></table></div>
 <p>{tr('ทดลอง ≥10 ช่วง กำไรเป็นบวกและลดลงจากยอดไม่มากกว่าตัวเทียบ · ผู้สมัคร ≥30 ช่วง ชนะทั้งต้นทุนปกติและต้นทุนสูง โดยยังมีกำไร · ผ่านการประเมิน ≥100 ช่วง ต้องมีหลักฐานทางสถิติและผ่านการทดลองตลาดสด','Trial ≥10 complete windows, positive return and no deeper drawdown. Candidate ≥30, profitable and ahead at both cost levels. Validated ≥100 with statistical evidence and a passing forward study.')}</p>
 <p className="gold">{tr('ระดับใช้เพื่อวิจัยเท่านั้น ยังไม่มีการเปิดพอร์ตใหม่ ผลย้อนหลังไม่รับรองผลในอนาคต','Research tiers only. No new portfolios. Historical performance does not guarantee future results.')}</p></section>
 </>}
 </main>
}
