import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Score={n:number;wins:number;gross:number;net:number;stress:number}
type Counts=Record<string,number>
type Panel={results:Record<string,Score>;counts:Counts;lowRR:number;scans:number}
type Journal={total:number;counts:Counts;entered:number;net:number;wins:number;causes:Counts;blocks:Counts}
type Report={at:number;journal:Journal|null;panels:Record<string,Record<string,Panel>>}

export default function Phase86(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>()
 const [style,pick]=useState('all')
 const [year,select]=useState('all')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study86.json',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!data)return <main className="workspace">{data===null?tr('ยังไม่มีผล รัน python -m server.phase86','Report unavailable. Run python -m server.phase86'):'…'}</main>
 const j=data.journal
 const rows=Object.entries(data.panels).flatMap(([symbol,periods])=>Object.entries(periods)
  .filter(([k])=>year==='all'||year===k).map(([k,p])=>({label:symbol+' · '+k,p,s:p.results[style]})))
 const sum=(k:keyof Score)=>rows.reduce((a,r)=>a+r.s[k],0)
 const signed=(v:number)=><b className={v<0?'h-down':v>0?'h-up':''}>{v>0?'+':''}{f(v,2)}</b>
 const rate=(w:number,n:number)=>n?f(w/n*100,2)+'%':'—'
 const styles={all:tr('ทุกแผน','All styles'),day:tr('ภายในวัน','Day'),swing:'Swing',position:tr('ถือยาว','Position')}
 const tabs=(pairs:Record<string,string>,value:string,onPick:(v:string)=>void)=><div className="meta-nav my-3 flex-wrap">{Object.entries(pairs).map(([k,name])=><button key={k} aria-pressed={value===k} onClick={()=>onPick(k)}>{name}</button>)}</div>
 const head=(labels:string[])=><thead><tr>{labels.map(v=><th key={v}>{v}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">86 · {tr('วิจัยเท่านั้น','Research only')}</span>
 <a className="h-up" href={routes[87]}>{tr('เทียบจุดเข้าซื้อ','Entry comparison')} ↗</a>
 <a className="h-up" href={routes[35]}>{tr('กลับหน้าแผน','Planner')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('ตรวจสูตรแผนเทรด','Planner replay')}</h1>
 <p>{tr('แยกบันทึกที่ระบบเห็นจริงจากการจำลองย้อนหลัง','Forward observations and historical simulation are evaluated separately')}</p></div></div>
 <section className="panel panel-pad"><h2>{tr('บันทึกติดตามแผน Phase 35','Phase 35 forward journal')}</h2>
 <p>{tr('ข้อมูล ณ','Snapshot')} {new Date(data.at).toLocaleString(language==='th'?'th-TH':'en-GB')}</p>
 {j?<><p>{tr('ทั้งหมด','Total')} {j.total} · HOLD {j.counts.HOLD??0} · {tr('เข้าแล้วสะสม','Ever entered')} {j.entered} · {tr('ขาดช่วง','Interrupted')} {j.counts.INTERRUPTED??0} · {tr('ปิดครบ','Closed')} {j.counts.CLOSED??0}</p>
 <p className="gold">{j.counts.CLOSED?<>{tr('ชนะ','Wins')} {rate(j.wins,j.counts.CLOSED)} · {signed(j.net)} USDT</>:tr('ยังไม่มีแผนปิดครบ จึงยังวัดอัตราชนะไม่ได้','No completed observations yet. Win rate unavailable.')}</p>
 <p className="hint">{tr('รอเพราะต้นทุนหรือสเปรด','Cost or spread block')} {j.blocks.cost??0} · {tr('ขาดช่วงจากการเริ่มใหม่','Restart interruptions')} {j.causes.restart??0} · {tr('ข้อมูลขาด','Feed gaps')} {j.causes.gap??0}</p></>:<p>{tr('ไม่มีสมุดบันทึก','Journal unavailable')}</p>}
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('จำลองจากแท่งราคา · เม.ย.–ก.ค.','Candle simulation · Apr–Jul')}</h2>
 <p className="gold">{tr('ไม่มีข้อมูลย้อนหลังครบเรื่องข่าว แรงซื้อขาย และราคาเสนอซื้อขาย จึงยืนยันผลของระบบสดไม่ได้','News, flow and bid/ask history unavailable. Live performance remains unverified.')}</p>
 {tabs({all:tr('ทั้งสองปี','Both years'),'2024':'2024','2025':'2025'},year,select)}
 {tabs(styles,style,pick)}
 <div className="grid gap-3 sm:grid-cols-3 my-4">
 <div><p>{tr('ชนะหลังต้นทุน','Net winners')} · {sum('wins')} / {sum('n')}</p><strong className="text-2xl">{rate(sum('wins'),sum('n'))}</strong></div>
 <div><p>{tr('สุทธิรวม','Total net')} · USDT</p><div className="text-2xl">{signed(sum('net'))}</div></div>
 <div><p>{tr('เมื่อต้นทุนเพิ่ม 50%','At 1.5× costs')} · USDT</p><div className="text-2xl">{signed(sum('stress'))}</div></div>
 </div>
 <div className="table-scroll"><table>{head([tr('เหรียญ · ปี','Asset · year'),tr('ปิดครบ','Closed'),tr('ชนะ','Wins'),tr('ก่อนต้นทุน','Gross'),tr('ต้นทุน','Costs'),tr('สุทธิ','Net'),tr('สุทธิ ×1.5 ต้นทุน','Stress net')])}
 <tbody>{rows.map(({label,s})=><tr key={label}><td>{label}</td><td>{s.n}</td><td>{rate(s.wins,s.n)}</td><td>{signed(s.gross)}</td><td>{f(s.gross-s.net,2)}</td><td>{signed(s.net)}</td><td>{signed(s.stress)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('รวมผลแผนปิดแยกเหรียญ ใช้ทุนอ้างอิง 10,000 USDT ต่อแผน ไม่มีพอร์ตร่วม','Closed plan sums by asset. Each uses a 10,000 USDT reference with no shared capital.')}</p>
 <details className="mt-4"><summary>{tr('การคัดกรองทุกสไตล์ · ปีที่เลือก','Screening across all styles · selected years')}</summary>
 <div className="table-scroll"><table>{head([tr('เหรียญ · ปี','Asset · year'),tr('สแกน','Scans'),tr('ติดแผนเดิม','Busy'),tr('ไม่ผ่าน','Blocked'),tr('ยกเลิก','Cancelled'),tr('หมดอายุ','Expired'),tr('ค้าง','Pending'),tr('ปิดครบ','Closed')])}
 <tbody>{rows.map(({label,p})=><tr key={label}><td>{label}</td><td>{p.scans}</td>{['busy','blocked','cancel','expired','pending','closed'].map(k=><td key={k}>{p.counts[k]??0}</td>)}</tr>)}</tbody></table></div></details>
 <p className="hint">{tr('สแกนทุก 5 นาที ใช้ราคาปิดแทนจุดอ้างอิง ตรวจเพียงว่าแต้มมีโอกาสถึง 70 เข้าเมื่อราคาเปิดนาทีถัดไปหรือหลังจากนั้นอยู่ในโซนและแนวโน้ม 5/15 นาทีขึ้น หากชนสองด้านในแท่งเดียวให้ออกที่จุดหยุดก่อน ค่าธรรมเนียม 0.10% ราคาคลาดเคลื่อน 0.05% ต่อข้าง','Five-minute scans use the closed price as reference and require a possible score of 70. Enter on a later minute open inside the zone with rising 5m/15m trends. Stop first on ambiguous bars. Fee 0.10% and slippage 0.05% each side.')}</p>
 </section></main>
}
