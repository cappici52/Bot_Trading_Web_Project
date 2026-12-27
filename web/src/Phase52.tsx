import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Result={net:number;stress:number;dd:number;count:number;wins:number;share:number|null;without:number;halves:number[];peak:number|null;trough:number|null;recovered:number|null;exposure:number;costs:number;states:Record<string,{n:number;mean:number|null;hold:number|null;excess:number}>}
type Panel={symbol:string;validation:boolean;start:number;total:number;n:number;hold:{net:number;dd:number};base:Result;scaled:Result;bounds:Record<string,number|null>;failures:string[]}
type Report={passed:boolean;panels:Panel[]}

export default function Phase52(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [asset,select]=useState('SOLUSDT')
 const [scaled,choose]=useState(false)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase52',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x?:number|null,n=2)=>x==null?'—':f(x*100,n)+'%'
 const value=(x:number)=><span className={x<0?'text-red-400':'h-up'}>{pct(x)}</span>
 const names=[tr('กฎเดิม','Original'),tr('ลดตามความผันผวน','Volatility sizing')]
 const states:Record<string,string>={strong:tr('ขึ้นแรง','Strong uptrend'),fading:tr('ขึ้นอ่อนแรง','Fading uptrend'),sideways:tr('แกว่งตัว','Sideways'),down:tr('ขาลง','Downtrend'),recovery:tr('ฟื้นตัว','Recovery')}
 const reasons:Record<string,string>={coverage:tr('ข้อมูลต่ำกว่า 90%','Coverage below 90%'),dd:tr('ลดลงจากยอดเกินเกณฑ์','Drawdown hurdle'),top:tr('ตัด 3 รอบแล้วไม่กำไร','No profit without top three'),net:tr('สุทธิไม่ชนะทั้งสองวิธี','Net hurdle'),stress:tr('ต้นทุนสูงไม่ชนะทั้งสองวิธี','Stress hurdle'),base:tr('ยังไม่ชัดเจนเมื่อเทียบกฎเดิม','Uncertain vs original'),hold:tr('ยังไม่ชัดเจนเมื่อเทียบซื้อแล้วถือ','Uncertain vs passive')}
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const p=report?.panels.find(x=>x.symbol===asset)
 const s=scaled?p?.scaled:p?.base
 const coin=(x:string)=>x.replace('USDT','')
 const date=(i:number|null)=>i==null?'—':new Date((p?.start??0)+i*86400000).toISOString().slice(0,10)
 const button=(on:boolean)=>on?'!text-emerald-300 !border-emerald-400 !bg-emerald-950':''
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">USDT · 52</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('กำไรพึ่งพารอบใหญ่แค่ไหน','How concentrated are the gains?')}</h1>
 <p>{tr('กฎปรับสัดส่วน Phase 50 · ทุนจำลอง 10,000 USDT · ย้อนหลังเท่านั้น','Phase 50 dynamic rule · 10,000 USDT simulation · Historical replay')}</p></div></div>
 {!report||!p||!s?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <div className="flex flex-wrap gap-2">{report.panels.map(a=><button key={a.symbol} aria-pressed={p===a} className={button(p===a)} onClick={()=>select(a.symbol)}>{coin(a.symbol)}</button>)}</div>
 <div className="my-3 flex gap-2 flex-wrap">{names.map((n,i)=><button key={n} aria-pressed={scaled===!!i} className={button(scaled===!!i)} onClick={()=>choose(!!i)}>{n}</button>)}</div>
 <h2>{coin(asset)} · {names[+scaled]}</h2>
 <p>{date(0)} – {date(p.total)} · {p.n} / {p.total} {tr('วันที่จับคู่ได้','matched days')} · {p.validation?tr('เหรียญแยกทดสอบ','Held-out asset'):tr('ข้อมูลเดิม','Reused history')}</p>
 <div className="grid gap-3 my-4 grid-cols-2 lg:grid-cols-4">
 {[[tr('ผลสุทธิสะสม','Net return'),pct(s.net)],[tr('ไม่รวม 3 รอบดีสุด','Without top 3'),pct(s.without)],[tr('ชนะ / รอบที่ถือ','Wins / positions'),s.wins+' / '+s.count],[tr('ลดลงสูงสุด','Max drawdown'),pct(s.dd)]].map(([name,v])=><div key={name} className="p-3 rounded-lg border border-slate-700"><div>{name}</div><strong className="block text-xl mt-2">{v}</strong></div>)}</div>
 <p>{tr('สัดส่วนของ 3 รอบดีที่สุดในผลรวมเปอร์เซ็นต์รอบที่ชนะ','Top three share of summed winning returns')} · <strong>{pct(s.share)}</strong></p>
 <div className="my-2 rounded bg-slate-700 h-2"><div className="h-full rounded bg-amber-400" style={{width:100*(s.share??0)+'%'}}/></div>
 <p className="hint">{tr('นับตั้งแต่เริ่มซื้อจนขายหมดเป็นหนึ่งรอบ รวมการทยอยปรับสถานะ ตัดรอบชนะสูงสุด 3 รอบแล้วทบต้นใหม่ตามลำดับเดิม','A position runs from entry to fully in cash, including partial changes. Recompound the remaining returns after removing up to three best winners.')}</p>
 </section>
 <section className="panel panel-pad"><h2>{tr('ช่วงขาดทุนหนักที่สุด','Deepest drawdown')}</h2>
 <div className="table-scroll"><table>{head([tr('วิธี','Rule'),tr('จุดสูงสุด','Peak'),tr('จุดต่ำสุด','Trough'),tr('กลับถึงยอดเดิม','Recovery'),tr('ลดลง','Decline'),tr('ครึ่งแรก','First half'),tr('ครึ่งหลัง','Second half')])}
 <tbody>{[p.base,p.scaled].map((a,i)=><tr key={i}><td>{names[i]}</td><td>{date(a.peak)}</td><td>{date(a.trough)}</td><td>{a.trough!=null&&a.recovered==null?tr('ยังไม่ฟื้น','Unrecovered'):date(a.recovered)}</td><td>{pct(a.dd)}</td><td>{value(a.halves[0])}</td><td>{value(a.halves[1])}</td></tr>)}</tbody></table></div>
 <p>{tr('ถือเหรียญเฉลี่ย','Average exposure')} {pct(s.exposure)} · {tr('ต้นทุน','Costs')} {f(s.costs,2)} USDT · {tr('สุทธิเมื่อต้นทุน ×1.5','Net at 1.5× costs')} {pct(s.stress)}</p>
 <h2 className="mt-4">{tr('สภาวะไหนช่วยหรือฉุดผลเทียบซื้อแล้วถือ','Which regimes helped vs passive?')}</h2>
 <div className="table-scroll"><table>{head([tr('สภาวะ','Regime'),tr('วัน','Days'),tr('เฉลี่ยรายวัน','Daily mean'),tr('ถือเหรียญเฉลี่ย','Passive mean'),tr('ผลสัมพัทธ์ทบต้น','Relative compounded')])}
 <tbody>{Object.entries(s.states).map(([k,a])=><tr key={k}><td>{states[k]}</td><td>{a.n}</td><td>{pct(a.mean,3)}</td><td>{pct(a.hold,3)}</td><td>{a.n?value(Math.expm1(a.excess)):'—'}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ผลสัมพัทธ์ใช้มูลค่าทบต้นของกลยุทธ์หารด้วยซื้อแล้วถือเฉพาะวันในสภาวะนั้นแล้วลบ 1 ค่าบวกแปลว่าทำได้ดีกว่า','Relative return divides compounded strategy wealth by passive wealth on those days and subtracts one. Positive means outperformance.')}</p>
 </section>
 <section className="panel panel-pad"><h2>{tr('ผลของการจำกัดขนาดสถานะ','Effect of volatility sizing')}</h2>
 <p className="gold">{report.passed?tr('ผ่านการทดสอบทั้งสองเหรียญ','Both transfer tests passed'):tr('ยังไม่ผ่านเกณฑ์ครบทั้งสองเหรียญ · ไม่มีการเปิดพอร์ตใหม่','Transfer criteria unmet · No new accounts')}</p>
 <div className="table-scroll"><table>{head([tr('เหรียญ','Coin'),tr('ซื้อแล้วถือ','Passive'),tr('เดิมสุทธิ','Original net'),tr('ปรับสุทธิ','Sized net'),tr('เดิมลดลง','Original DD'),tr('ปรับลดลง','Sized DD'),tr('ปรับตัด 3 รอบ','Sized ex-top 3')])}
 <tbody>{report.panels.map(a=><tr key={a.symbol} className={a===p?'bg-emerald-950':''}><td>{coin(a.symbol)}{a.validation?' *':''}</td><td>{pct(a.hold.net)}</td><td>{value(a.base.net)}</td><td>{value(a.scaled.net)}</td><td>{pct(a.base.dd)}</td><td>{pct(a.scaled.dd)}</td><td>{value(a.scaled.without)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('BTC ETH SOL BNB · ก.ค. 2022–ก.ค. 2025 | XRP LTC · ก.พ. 2019–ต.ค. 2020 | * ONT RVN · ก.ค. 2023–ก.ค. 2025 ใช้คนละช่วงเวลา เปรียบเทียบในแถวเดียวกัน','BTC ETH SOL BNB · Jul 2022–Jul 2025 | XRP LTC · Feb 2019–Oct 2020 | * ONT RVN · Jul 2023–Jul 2025. Compare within each row.')}</p>
 {report.panels.filter(a=>a.validation).map(a=><p key={a.symbol} className="my-2"><strong>{coin(a.symbol)}</strong> · {a.failures.map(k=>reasons[k]).join(' · ')||tr('ผ่าน','Passed')}</p>)}
 <p>{tr('จำกัดเป้าตามความผันผวนรายปีจาก 168 ชั่วโมงก่อนตัดสินใจ ใช้ 40% หารด้วยความผันผวนเมื่อผลลัพธ์ต่ำกว่าเป้าเดิม ยังคงกฎทยอยปรับเดิม ตัวเลข 40% ไม่ใช่เพดานขาดทุน','Cap the target at 40% divided by annualized volatility from the prior 168 hours. Original step limits still apply. This does not cap losses.')}</p>
 <p className="hint">{tr('เหรียญทดสอบใช้ช่วงเวลาที่ซ้อนกับชุดเดิม ผลย้อนหลังไม่ยืนยันผลในอนาคต','Held-out assets share dates with prior research. Historical results cannot establish future performance.')}</p></section>
 </>}
 </main>
}
