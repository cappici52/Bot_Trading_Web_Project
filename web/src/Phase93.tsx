import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Stats={plans:number;closed:number;wins:number;ambiguous:number;gross:number;cost:number;net:number;stress:number;pf:number|null;mean:number|null}
type Method={mode:string;target:number|null;summary:Stats;cuts:Record<string,Record<string,Stats>>}
type Group={total:number;counts:Record<string,number>;methods:Method[]}
type Report={at:number;start:number|null;groups:Record<string,Group>}

export default function Phase93(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report>(),[failed,fail]=useState(false)
 const [group,choose]=useState('WAIT_CONFIRM'),[method,select]=useState(3),[cut,split]=useState('score')
 useEffect(()=>{
  const c=new AbortController()
  let timer=0
  async function load(){
   try{
    const opts={cache:'no-store' as const,signal:AbortSignal.any([c.signal,AbortSignal.timeout(10000)])}
    let r=await fetch('/api/comparison93',opts)
    if(r.status===404)r=await fetch('/study93.json',opts)
    if(!r.ok)throw Error()
    const value=await r.json()
    if(!c.signal.aborted){set(value);fail(false)}
   }catch{if(!c.signal.aborted)fail(true)}
   if(!c.signal.aborted)timer=window.setTimeout(load,60000)
  }
  void load()
  return ()=>{c.abort();clearTimeout(timer)}
 },[])
 const names:Record<string,string>={
  WAIT_CONFIRM:tr('ผ่านด่านแรก','Awaited confirmation'),HOLD:tr('ระบบให้รอ','Held back'),
  score:tr('คะแนนเดิม','Original score'),regime:tr('สภาพตลาด','Regime'),symbol:tr('เหรียญ','Asset'),style:tr('รูปแบบ','Style'),
  range:tr('ในกรอบ','Range'),down:tr('ขาลง','Downtrend'),up:tr('ขาขึ้น','Uptrend'),volatile:tr('ผันผวนสูง','Volatile'),
  day:tr('ภายในวัน','Day'),swing:tr('สวิง','Swing'),position:tr('ระยะยาว','Position')}
 const label=(m:Method)=>(m.mode==='zone'?tr('รอโซน','Zone'):tr('เปิดนาทีถัดไป','Next open'))+' · '+(m.target?'TP'+m.target:tr('เลื่อน SL','Trail'))
 const g=data?.groups[group],m=g?.methods[method]
 const amount=(n:number)=><b className={n<0?'h-down':n>0?'h-up':''}>{f(n,2)}</b>
 function table(rows:[string,Stats][],interactive=false){
  return <div className="table-scroll"><table><thead><tr>
   {[interactive?tr('เลือกวิธีเพื่อดูรายละเอียด','Select method'):names[cut],tr('ปิด / แผน','Closed / plans'),tr('ชนะ','Wins'),
    tr('อัตราชนะ','Win rate'),tr('ก่อนต้นทุน','Gross'),tr('ต้นทุน','Cost'),tr('สุทธิ','Net'),tr('ต้นทุน ×2 สุทธิ','Net at 2× cost'),
    tr('เฉลี่ยต่อเทรด','Mean return'),'PF',tr('กำกวม','Ambiguous')].map(h=><th key={h}>{h}</th>)}
  </tr></thead><tbody>{rows.map(([key,s],i)=><tr key={key}>
   <td>{interactive?<button className={method===i?'h-up':'underline'} aria-pressed={method===i} onClick={()=>select(i)}>{method===i?'✓ ':''}{key}</button>:names[key]??key}</td>
   <td>{s.closed} / {s.plans}</td><td>{s.wins}</td><td>{s.closed>=30?f(100*s.wins/s.closed,1)+'%':'—'}</td>
   {s.closed?<><td>{f(s.gross)}</td><td>{f(s.cost)}</td><td>{amount(s.net)}</td><td>{amount(s.stress)}</td>
    <td>{s.mean===null?'—':f(s.mean*100,3)+'%'}</td><td>{s.pf===null?'—':f(s.pf)}</td><td>{s.ambiguous}</td></>:<td colSpan={7}>—</td>}
  </tr>)}</tbody></table></div>
 }
 return <main className="workspace hz meta mx-auto">
  <header className="desk-row flex-wrap"><strong>PAPER DESK</strong><span className="tag">93 · {tr('ย้อนหลังเท่านั้น','Replay only')}</span>
   <a href={routes[94]}>{tr('ย้อนดูผลงาน','Strategy archive')} ↗</a>
   <a href={routes[92]}>{tr('แผนวันนี้','Daily plans')} ↗</a><a href={routes[91]}>{tr('ผลติดตามสด','Forward results')} ↗</a>
   <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button>
  </header>
  <div className="workspace-header"><div><h1>{tr('ทดสอบจุดเข้าและจุดออก','Entry and exit comparison')}</h1>
   <p>{data?(data.start?time(data.start)+' – ':'')+time(data.at):failed?'':'…'}</p>
   {(failed||data&&Date.now()-data.at>3600000)&&<p className="gold">{tr('ข้อมูลไม่พร้อมหรือรายงานเก่า','Unavailable or stale snapshot')}</p>}
  </div></div>
  {data&&g&&m&&<>
   <section className="panel panel-pad">
    <div className="meta-nav flex-wrap mb-3">{Object.entries(data.groups).map(([k,v])=><button key={k} aria-pressed={k===group} onClick={()=>choose(k)}>{names[k]} ({v.total})</button>)}</div>
    <h2>{tr('เทียบได้','Matched')} {g.counts.matched??0} / {g.total} · {tr('รอข้อมูล','Pending')} {g.counts.pending??0} · {tr('ขาดช่วง','Gaps')} {g.counts.gap??0} · {tr('หมดเวลาก่อนเริ่ม','Expired before start')} {g.counts.expired??0}</h2>
    <p className="gold my-2">{tr('สมมติเข้าโดยข้ามการยืนยันสด แผนอาจซ้อนกัน ผลรวม USDT จึงใช้เปรียบเทียบวิธีเท่านั้น','Replay bypasses live confirmation. Plans can overlap. USDT sums compare methods only.')}</p>
    {table(g.methods.map(x=>[label(x),x.summary]),true)}
    <p className="hint mt-3">{tr('ใช้ชุดแผนเดียวกันทั้ง 8 วิธี ไม่เข้าให้นับศูนย์ในผลรวม ค่าเฉลี่ยคิดจากเงินที่ใช้ต่อเทรดที่ปิดแล้ว ซ่อนอัตราชนะหากปิดไม่ถึง 30 ครั้ง และซ่อน PF เมื่อไม่มีผลขาดทุน','Same plans for all eight methods. No entry contributes zero to totals. Mean return uses invested capital per close. Win rate requires 30 closes. PF requires losses.')}</p>
   </section>
   <section className="panel panel-pad mt-4">
    <h2>{label(m)} · {names[group]}</h2>
    {m.summary.closed<30&&<p className="gold">{tr('ตัวอย่างน้อยเกินไปที่จะสรุปความแม่นยำ','Too few closes to assess accuracy.')}</p>}
    <div className="meta-nav flex-wrap my-3">{Object.keys(m.cuts).map(k=><button key={k} aria-pressed={cut===k} onClick={()=>split(k)}>{names[k]}</button>)}</div>
    {Object.keys(m.cuts[cut]).length?table(Object.entries(m.cuts[cut])):<p>—</p>}
    <p className="hint mt-3">{tr('ใช้ราคาเปิดแท่งปิด 1 นาทีหลังบันทึกแผน รอเปิดในโซนหรือใช้แท่งถัดไปหากอยู่ระหว่าง SL กับ TP1 เป้าคงที่ขายทั้งหมด ส่วนแบบเลื่อน SL เริ่มเลื่อนหลังแตะ TP1 มีผลนาทีถัดไปและออกที่ TP3 หากยังไม่หยุดหรือหมดเวลา','Closed 1m bars after recording. Wait for an open in the zone or use the next open between SL and TP1. Fixed targets exit in full. Trailing begins the minute after TP1, with TP3 as final target unless stopped or timed out.')}</p>
    <p className="hint">{tr('นาทีที่ลำดับราคาไม่ชัดเจนให้ SL มาก่อน ค่าธรรมเนียม 0.1% และราคาคลาดเคลื่อน 0.05% ต่อขา ไม่มีสเปรดจริงย้อนหลังหรือการตรวจสภาพคล่อง PF คือกำไรรวมสุทธิหารด้วยขนาดขาดทุนรวมสุทธิ','Ambiguous bars use stop first. Per side 0.1% fee and 0.05% slippage. Historical spread and liquidity unavailable. PF divides summed net gains by absolute summed net losses.')}</p>
   </section>
  </>}
 </main>
}
