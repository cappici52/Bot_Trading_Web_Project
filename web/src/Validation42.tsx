import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Ref={key:string;net:number;stress:number;dd:number}
type Result=Ref&{size:number;best:string|null;without:number|null;contribution:number;bounds:number[];failures:string[]}
type Panel={key:string;start:number;end:number;names:string[];refs:Ref[];rows:Result[]}
type Data={panels:Panel[];eligible:string[]}
const date=(t:number)=>new Date(t).toISOString().slice(0,10)
const coin=(s:string)=>s.slice(0,-4)

export default function Validation42(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Data|null>(),[index,pick]=useState(2),[size,allocate]=useState(1)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/validation42',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(x=>{if(!c.signal.aborted)set(x)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const names:Record<string,string>={
  assets:tr('เหรียญใหม่ · ช่วงเดิม','New assets · earlier period'),
  time:tr('เหรียญเดิม 10 ตัว · ช่วงใหม่','10 familiar assets · later period'),
  both:tr('เหรียญใหม่ · ช่วงใหม่','New assets · later period'),
  btc:'BTC',basket:tr('ถือเท่ากัน 11 เหรียญ','Hold all 11 equally'),
  W2:tr('สัปดาห์ · 2','Weekly · 2'),M2:tr('เดือน · 2*','Monthly · 2*'),
  M3:tr('เดือน · 3','Monthly · 3'),M5:tr('เดือน · 5','Monthly · 5'),
  net:tr('ผลตอบแทน','Return'),stress:tr('ต้นทุนเพิ่ม','Stress'),dd:tr('ขาดทุนสูงสุด','Drawdown'),
  without:tr('ถอดตัวทำกำไร','Exclusion'),bounds:tr('ความเชื่อมั่น','Uncertainty')}
 const pct=(v:number)=>f(v*100,2)+'%'
 const result=(v:number|null)=>v===null?'—':<span className={v<0?'text-red-400':'h-up'}>{pct(v)}</span>
 const btn=(active:boolean)=>'border rounded-md px-3 py-2 '+(active?'h-up bg-teal-950':'border-slate-700')
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const p=data?.panels[index],rows=p?.rows.filter(r=>r.size===size)
 const id=tr('รอบ · จำนวนสูงสุด','Period · max coins')
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">RESEARCH · 42</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('เปลี่ยนเหรียญและช่วงเวลาแล้วยังชนะไหม','Do the results hold up?')}</h1>
 <p>{tr('ตรวจกลยุทธ์ Phase 41 · ย้อนหลัง · พอร์ตละ 10,000 USDT','Phase 41 validation · Historical · 10,000 USDT each')}</p></div>
 {data&&<strong className="gold">{tr('ผ่านครบสามชุด','Pass all three')} · {data.eligible.length} / 8</strong>}</div>
 {!data||!rows||!p?<p>{data===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <div className="desk-row flex-wrap">{data.panels.map((v,i)=><button key={v.key} aria-pressed={i===index} className={btn(i===index)} onClick={()=>pick(i)}>{names[v.key]}</button>)}</div>
 <h2 className="py-3">{date(p.start)} → {date(p.end)} UTC</h2>
 <p className="hint">{p.names.map(coin).join(' · ')}</p>
 <div className="desk-row flex-wrap py-3">{p.refs.map(r=><strong key={r.key}>{names[r.key]} {result(r.net)} · DD {pct(r.dd)}</strong>)}</div>
 <div className="desk-row flex-wrap">{[1,.5].map(s=><button key={s} className={btn(size===s)} aria-pressed={size===s} onClick={()=>allocate(s)}>
 {s===1?tr('ใช้ทุนเต็ม','Full budget'):tr('กันเงินสด 50%','Reserve 50% cash')}</button>)}</div>
 <div className="table-scroll"><table>{head([id,tr('สุทธิ','Net'),tr('ลดลงสูงสุด','Max DD'),tr('สุทธิเมื่อต้นทุน +50%','Net at +50% costs'),tr('เหรียญทำกำไรสูงสุด','Top contributor'),tr('สุทธิเมื่อถอดออก','Net without it')])}
 <tbody>{rows.map(r=><tr key={r.key}><td>{names[r.key]}</td><td>{result(r.net)}</td><td>{pct(r.dd)}</td><td>{result(r.stress)}</td>
 <td>{r.best?coin(r.best):tr('ไม่มีเหรียญทำกำไร','No profitable asset')}</td><td>{result(r.without)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('* รายเดือน 2 เหรียญไม่ใช้กฎลดการสลับ ส่วนอีกสามแบบใช้กฎเดิมจาก Phase 41 · ถอดเหรียญที่สร้างกำไรสูงสุดแล้วจัดอันดับใหม่ตั้งแต่ต้น','* Monthly 2 skips the retention buffer. The other three keep it. The exclusion test reranks from the start without the largest positive contributor.')}</p>
 </section>
 <section className="panel panel-pad">
 <h2>{tr('เกณฑ์ที่ยังไม่ผ่านในชุดนี้','Unmet criteria in this panel')}</h2>
 <div className="table-scroll"><table>{head([id,tr('ขอบล่างเทียบ BTC','Lower vs BTC'),tr('ขอบล่างเทียบกลุ่ม','Lower vs basket'),tr('ไม่ผ่าน','Unmet')])}
 <tbody>{rows.map(r=><tr key={r.key}><td>{names[r.key]}</td><td>{result(r.bounds[0])}</td><td>{result(r.bounds[1])}</td><td>{r.failures.map(k=>names[k]).join(' · ')||tr('ผ่าน','Pass')}</td></tr>)}</tbody></table></div>
 <p>{tr('ผลสุทธิต้องเป็นบวกและชนะทั้งสองเกณฑ์เทียบที่ต้นทุน 0.15% และ 0.225% ต่อขา ลดลงสูงสุดไม่เกิน 30% และยังมีกำไรเมื่อถอดตัวทำกำไรสูงสุด','Require positive returns above both benchmarks at 0.15% and 0.225% per side, drawdown at most 30% and positive returns after exclusion.')}</p>
 <p className="hint">{tr('ขอบล่างของผลตอบแทนสัมพัทธ์ต้องเป็นบวกทั้งคู่ สุ่มซ้ำช่วงละ 28 วัน 10,000 รอบ ปรับเกณฑ์สำหรับ 48 การเปรียบเทียบ ข้อมูลช่วงใหม่อาจซ้อนกับงานวิจัยอื่นและมีอคติจากการเลือกเหรียญ','Both relative growth lower bounds must exceed zero. 10,000 resamples in 28-day blocks, adjusted for 48 comparisons. Periods can overlap other research. Asset selection bias applies.')}</p>
 <p className="gold">{data.eligible.length?tr('เตรียมบัญชีจำลองแยกและหยุดไว้','Separate paper accounts staged and halted'):tr('ไม่มีพอร์ตผ่าน จึงไม่เปิดบัญชีจำลองเพิ่ม','No qualifying rule. No additional paper account opened.')}</p>
 </section></>}
 </main>
}
