import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Trade={symbol:string;t:number;minutes:number;entry:number;sale:number;why:'time'|'stop';original:number;macro:number|null;net:number;best:number|null;mfe:number;mae:number;greenLoss:boolean;delay:number;early:number;day7:number}
type Report={panels:Record<string,Trade[]>}
const assets=['BTCUSDT','ETHUSDT','SOLUSDT']
const above=(r:Trade,n:number)=>r.net<0&&r.best!=null&&r.best>=n
const rebound=(r:Trade)=>r.why==='stop'&&r.day7>0

export default function Phase77(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,choose]=useState('all'),[macro,toggle]=useState(false)
 const [asset,select]=useState('all'),[filter,show]=useState('all')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study77.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!report)return <main className="workspace">{report===null?tr('ยังไม่มีรายงาน โปรดรัน python -m server.phase77','Report unavailable. Run python -m server.phase77'):'…'}</main>
 const all=tr('ทั้งหมด','All')
 const periods:Record<string,string>={all,repeat:'05 Jan 2021 – 31 Mar 2022',q2:'Q2 2022',q322:'Q3 2022',q422:'Q4 2022',q123:'Q1 2023',q323:'Q3 2023',q4:'Q4 2023',dev:'2024',test:'Jan–Jul 2025'}
 const pool=(period==='all'?Object.values(report.panels).flat():report.panels[period]).filter(r=>!macro||r.macro!=null)
 const group=(s:string)=>pool.filter(r=>s==='all'||s===r.symbol)
 const rows=group(asset)
 const loss=rows.filter(r=>r.net<0)
 const filters:Record<string,[string,(r:Trade)=>boolean]>={
  all:[all,()=>true],loss:[tr('ขาดทุน','Losses'),r=>r.net<0],green:[tr('เคยบวกแล้วขาดทุน','Green to loss'),r=>r.greenLoss],
  one:[tr('เคยบวก ≥1% แล้วขาดทุน','Lost after ≥1%'),r=>above(r,.01)],three:[tr('เคยบวก ≥3% แล้วขาดทุน','Lost after ≥3%'),r=>above(r,.03)],
  rebound:[tr('ตัดขาดทุนแล้ววันที่ 7 บวก','Positive at day 7 after stop'),rebound]}
 const journal=rows.filter(filters[filter][1]).sort((a,b)=>b.t-a.t)
 const head=(a:string[])=><thead><tr>{a.map(k=><th key={k}>{k}</th>)}</tr></thead>
 const value=(n:number|null,unit='%',digits=2)=><span className={n==null?'':n<0?'h-down':n>0?'h-up':''}>{n==null?'—':f(n*(unit?100:1),digits)+unit}</span>
 const mean=(a:Trade[],k:'net'|'delay'|'early'|'mfe'|'mae')=>a.length?a.reduce((n,r)=>n+r[k],0)/a.length:null
 const pp=tr(' จุด',' pp')
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">77 · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 <a className="h-up" href={routes[78]}>Phase 78 ↗</a>
 <a className="h-up" href={routes[76]}>Phase 76 ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('คุณภาพจุดเข้าและออก','Entry and exit timing')}</h1>
 <p>{tr('ใช้ข้อมูลที่เคยวิจัยแล้ว เลือกพอร์ตเดียวเพื่อไม่นับเทรดซ้ำ ไม่มีการส่งคำสั่ง','Previously studied samples. One portfolio at a time to avoid double counting. No orders.')}</p></div></div>
 <section className="panel panel-pad">
 <div className="meta-nav">{[tr('Phase 74 เดิม','Phase 74 original'),tr('สัปดาห์ + วัน','Week + day')].map((v,i)=><button key={v} aria-pressed={macro===!!i} onClick={()=>toggle(!!i)}>{v}</button>)}</div>
 <div className="meta-nav my-4">{Object.entries(periods).map(([k,v])=><button key={k} aria-pressed={k===period} onClick={()=>choose(k)}>{v}</button>)}</div>
 <h2>{tr('เฉลี่ยต่อเทรด เลือกเหรียญเพื่อดูรายละเอียด','Per-trade averages. Select an asset for details.')}</h2>
 <div className="table-scroll"><table>{head([tr('เหรียญ','Asset'),tr('ชนะ / เข้า','Wins / entries'),tr('สุทธิ','Net'),tr('ขึ้นสูงสุด','Peak gain'),tr('ลงต่ำสุด','Worst dip'),tr('เข้า +1 ชม. Δ','Delay 1h Δ'),tr('ออก 24 ชม. Δ','Exit 24h Δ'),tr('ตัดขาดทุน / เข้า','Stops / entries')])}
 <tbody>{['all',...assets].map(s=>{
 const a=group(s)
 return <tr key={s} className={asset===s?'h-selected':''}><td><button aria-pressed={asset===s} onClick={()=>select(s)}>{s==='all'?all:s}</button></td>
 <td>{a.filter(r=>r.net>0).length}/{a.length}</td><td>{value(mean(a,'net'))}</td><td>{value(mean(a,'mfe'))}</td><td>{value(mean(a,'mae'))}</td>
 <td>{value(mean(a,'delay'),pp,3)}</td><td>{value(mean(a,'early'),pp,3)}</td><td>{a.filter(r=>r.why==='stop').length}/{a.length}</td></tr>})}</tbody></table></div>
 <p className="hint">{tr('Δ คือผลต่างจากเดิมเป็นจุดเปอร์เซ็นต์ ค่าบวกคือดีขึ้น ทุกเทรดมีน้ำหนักเท่ากัน ตัวเลขนี้ไม่ใช่ผลตอบแทนรวมพอร์ต','Δ is the change in percentage points. Positive means better. Equal trade weights, not compounded portfolio returns.')}</p>
 <details><summary>{tr('วิธีคำนวณและข้อจำกัด','Method and limits')}</summary>
 <p>{tr('สูงสุดและต่ำสุดวัดจากราคาเข้าก่อนต้นทุนจนขาย ตัดแท่งขายออกยกเว้นราคาเปิดและราคาขาย เพราะไม่ทราบลำดับราคาในนาทีนั้น กำไรที่เคยมีวัดจากราคาปิดรายนาทีก่อนขาย หักค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อข้าง','Extremes are gross from entry through sale. Only the open and fill count in the exit minute because price order is unknown. Best net uses prior minute closes with 0.10% fee and 0.05% slippage per side.')}</p>
 <p>{tr('ลองแยกกันสองแบบ คือเลื่อนซื้อ 1 ชั่วโมงโดยคงวันหมดอายุเดิมและคำนวณจุดหยุดใหม่ หรือขายเมื่อครบ 24 ชั่วโมงหากยังไม่ถูกตัดขาดทุน ใช้ทุกรายการตามกฎเดิม แม้เคยขายก่อนชั่วโมงแรก วันที่ 7 สมมติถือจนครบโดยไม่หยุดขาดทุน','Separate scenarios delay entry by one hour with a reset stop and unchanged deadline, or exit after 24 hours unless stopped earlier. All entries count, even first-hour stops. Day 7 assumes no stop.')}</p></details></section>
 <section className="panel panel-pad mt-4"><h2>{asset==='all'?all:asset} · {tr('เคยบวกก่อนจบขาดทุน','Positive before loss')} {loss.filter(r=>r.greenLoss).length}/{loss.length}</h2>
 <p>{tr('เลือกกลุ่มเพื่อดูรายการ ตัวเลขแต่ละกลุ่มอาจซ้อนกัน','Choose a group to inspect trades. Counts can overlap.')}</p>
 <div className="meta-nav my-3">{Object.entries(filters).map(([k,[v,pred]])=><button key={k} aria-pressed={k===filter} onClick={()=>show(k)}>{v} ({rows.filter(pred).length})</button>)}</div>
 <div className="table-scroll max-h-96"><table>{head([tr('เวลาเข้า','Entered'),tr('เหรียญ','Asset'),tr('ราคาเข้า','Entry'),tr('ราคาขาย','Sale'),tr('นาทีที่ถือ','Minutes'),tr('เหตุผล','Exit'),tr('ขึ้นสูงสุด','Peak gain'),tr('ลงต่ำสุด','Worst dip'),tr('ปิดดีที่สุดสุทธิ','Best net close'),tr('สุทธิ','Net'),'USDT',tr('เข้า +1 ชม. Δ','Delay 1h Δ'),tr('ออก 24 ชม. Δ','Exit 24h Δ'),tr('ถือ 7 วัน','Hold 7d')])}
 <tbody>{journal.map(r=><tr key={r.symbol+r.t}><td>{time(r.t)}</td><td>{r.symbol}</td><td>{f(r.entry,4)}</td><td>{f(r.sale,4)}</td><td>{r.minutes}</td><td>{r.why==='stop'?tr('ตัดขาดทุน','Stop'):'7d'}</td>
 <td>{value(r.mfe)}</td><td>{value(r.mae)}</td><td>{value(r.best)}</td><td>{value(r.net)}</td><td>{value(macro?r.macro:r.original,'')}</td><td>{value(r.delay,pp)}</td><td>{value(r.early,pp)}</td><td>{value(r.day7)}</td></tr>)}</tbody></table></div>
 {!journal.length&&<p>{tr('ไม่มีรายการตรงเงื่อนไข','No matching trades')}</p>}</section></main>
}
