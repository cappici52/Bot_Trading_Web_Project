import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Stats={total:number;closed:number;wins:number;losses:number;net:number|null;positive:number;negative:number;pending:number;gaps:number}
type Item={id:number;symbol:string;created:number;group:string;distinct:boolean;outcome:string;cause?:string;reason?:string;entry:number;sl:number;targets:number[];reached:number;buy?:number;sell?:number;pnl?:number;entered?:number;exited?:number;exitMinute?:number;missing?:number;fromTime?:number;ambiguous?:boolean;stopAtExit?:number;blocks:string[]}
type Report={at:number;cooldown?:number;groups:Record<string,Stats>;distinct:Stats;items:Item[]}

export default function Phase91(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>()
 const [group,select]=useState('recovered'),[page,move]=useState(0)
 const [unique,toggle]=useState(true),[offline,mark]=useState(false)
 useEffect(()=>{
  const c=new AbortController()
  let timer=0
  async function read(){
   try{
    const opts={signal:c.signal,cache:'no-store' as const}
    let r=await fetch('/api/recovery91',opts)
    if(r.status===404)r=await fetch('/study91.json',opts)
    if(!r.ok)throw Error()
    const v=await r.json()
    if(!c.signal.aborted){set(v);mark(false)}
   }catch{if(!c.signal.aborted){set(prev=>prev??null);mark(true)}}
   if(!c.signal.aborted)timer=window.setTimeout(read,60000)
  }
  void read()
  return ()=>{c.abort();clearTimeout(timer)}
 },[])
 if(!data)return <main className="workspace">{data===null?tr('รายงานยังไม่พร้อม ระบบจะตรวจซ้ำ','Recovery report unavailable. Retrying.'):'…'}</main>
 const names:Record<string,string>={forward:tr('ติดตามสด','Forward'),recovered:tr('กู้หลังเข้าจำลอง','After recorded entry'),unconfirmed:tr('สมมติกรณีรอยืนยัน','Unconfirmed scenarios'),held:tr('สมมติกรณี HOLD','HOLD scenarios')}
 const copy:Record<string,string>={
 forward:tr('เฉพาะผลที่ติดตามด้วยราคาสดจนปิดครบจึงใช้วัดอัตราชนะ แผนที่ขาดช่วงแยกไว้อีกกลุ่ม','Only uninterrupted closes count toward the forward win rate. Interrupted plans are separate.'),
 recovered:tr('มีหลักฐานการเข้าจำลอง ใช้ราคาเข้าเดิม แล้วประมาณจุดออกจากแท่งปิดเต็มนาทีถัดจากหลักฐานล่าสุด','Recorded simulated entry. Estimate exits from full minute candles after the last saved observation.'),
 unconfirmed:tr('ขาดช่วงก่อนยืนยันเข้า ทดลองว่าถ้าเข้าในโซนจะเกิดอะไรขึ้น ไม่มีหลักฐานว่าซื้อ','Interrupted before confirmation. Hypothetical zone entries only. No observed buy.'),
 held:tr('จำลองแผนที่ระบบให้รอ โดยไม่ใช้เงื่อนไขยืนยัน กำไรคือโอกาสที่อาจพลาด ขาดทุนคือความเสียหายที่อาจหลีกเลี่ยง','Replay skipped plans without confirmation. Positive results show possible missed gains, negative results possible avoided losses.')}
 const labels:Record<string,string>={closed:tr('ปิดครบ','Closed'),pending:tr('รอแท่งปิด','Pending'),gap:tr('ข้อมูลขาด','Gap'),unavailable:tr('ข้อมูลไม่พอ','Unavailable'),cancel:tr('ยกเลิกก่อนเข้า','Invalidated'),expired:tr('หมดเวลา','Expired'),cancelled:tr('ยกเลิก','Cancelled'),wait_confirm:tr('รอยืนยัน','Awaiting confirmation'),tracking:tr('กำลังติดตาม','Tracking'),exit_pending:tr('รอออก','Exit pending'),stop:tr('จุดหยุด','Stop'),tp3:'TP3',time:tr('ครบเวลาถือ','Timeout'),restart:tr('เริ่มใหม่','Restart'),pause:tr('พักระบบ','Paused')}
 const money=(n?:number|null)=>n==null?'—':<b className={n<0?'h-down':n>0?'h-up':''}>{n>0?'+':''}{f(n,2)}</b>
 const price=(v?:number)=>v==null?'—':f(v,2)
 const filtered=group==='held'&&unique
 const stats=filtered?data.distinct:data.groups[group]
 const rows=data.items.filter(x=>x.group===group&&(!filtered||x.distinct))
 const pages=Math.max(1,Math.ceil(rows.length/12)),i=Math.min(page,pages-1)
 const stale=offline||Date.now()-data.at>12*60000
 const head=(names:string[])=><thead><tr>{names.map(v=><th key={v}>{v}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">91 · {tr('ติดตามผล','Outcomes')}</span>
 <a className="h-up" href={routes[35]}>{tr('แผนเทรด','Planner')} ↗</a><a className="h-up" href={routes[69]}>Phase 69 ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('กู้ผลแผนขาดช่วง','Plan recovery')}</h1>
 <p className={stale?'gold':''}>{stale?tr('รายงานอาจเก่า','Possibly stale'):tr('ตรวจล่าสุด','Last review')} · {time(data.at)}</p></div></div>
 <section className="panel panel-pad">
 <h2>{tr('ผลติดตามสดที่ปิดครบ','Completed forward observations')} · {data.groups.forward.closed}</h2>
 <p className="gold">{data.groups.forward.closed?tr('แยกผลย้อนหลังออกแล้ว','Historical outcomes excluded'):tr('ยังไม่มีผลสดเพียงพอสำหรับคำนวณอัตราชนะ','No completed forward trades to calculate a win rate.')}</p>
 {data.cooldown&&<p className="gold">{tr('พักการขอข้อมูลจนถึง','History cooldown until')} {time(data.cooldown)}</p>}
 <div className="meta-nav my-3 flex-wrap">{Object.entries(names).map(([k,v])=><button key={k} aria-pressed={group===k} onClick={()=>{select(k);move(0)}}>{v} ({data.groups[k].total})</button>)}</div>
 <p>{copy[group]}</p>
 {group==='held'&&<label><input type="checkbox" checked={unique} onChange={e=>{toggle(e.target.checked);move(0)}}/> {tr('ใช้รายการเข้าแรกที่ไม่ทับกันต่อเหรียญ','First non-overlapping entries per asset')}</label>}
 <div className="grid gap-4 sm:grid-cols-3 my-4">
 <div>{tr('ชนะ / ปิดครบ','Wins / closed')}<div className="text-2xl">{stats.wins} / {stats.closed} {stats.closed?' · '+f(100*stats.wins/stats.closed,1)+'%':''}</div></div>
 <div>{tr('รวมสุทธิ · USDT','Net sum · USDT')}<div className="text-2xl">{money(stats.net)}</div></div>
 <div>{tr('ข้อมูลขาด / ยังไม่จบ','Gaps / pending')}<div className="text-2xl">{stats.gaps} / {stats.pending}</div></div>
 </div>
 {stats.closed>0&&<p>{tr('รวมกำไร / รวมขาดทุน','Gains / losses')} · {money(stats.positive)} / {money(stats.negative)} USDT</p>}
 </section>
 <section className="panel panel-pad mt-4"><h2>{names[group]} · {stats.total}</h2>
 <div className="table-scroll"><table>{head([tr('แผน · เวลาเริ่ม','Plan · created'),tr('สถานะ','Status'),tr('ราคาเข้า','Entry'),tr('ถึงเป้า','Reached'),tr('ราคาออก','Exit'),tr('สุทธิ USDT','Net USDT')])}
 <tbody>{rows.slice(i*12,i*12+12).map(r=><tr key={r.id}><td><details><summary>#{r.id} · {r.symbol} · {time(r.created)}</summary>
 <p>{tr('แผน','Plan')} {price(r.entry)} · SL {price(r.sl)} · TP {r.targets.map(price).join(' / ')}</p>
 {r.cause&&<p>{labels[r.cause]||r.cause}</p>}
 {r.entered&&<p>{tr('เข้า','Entered')} {time(r.entered)}</p>}
 {r.fromTime&&<p>{tr('เริ่มจำลอง','Replay from')} {time(r.fromTime)}</p>}
 {r.stopAtExit!=null&&<p>SL {price(r.stopAtExit)}</p>}
 {(r.exitMinute||r.exited)&&<p>{tr('ออก','Exit')} {time((r.exitMinute||r.exited)!)}</p>}
 {r.missing&&<p>{tr('ขาดตั้งแต่','Missing from')} {time(r.missing)}</p>}
 {r.ambiguous&&<p className="gold">{tr('แตะสองด้านในแท่งเดียว ใช้จุดหยุดก่อน','Ambiguous candle. Stop first.')}</p>}
 {r.blocks.length>0&&<p>{r.blocks.join(' · ')}</p>}</details></td>
 <td>{labels[r.outcome]||r.outcome}{r.reason?' · '+(labels[r.reason]||r.reason):''}</td>
 <td>{price(r.buy)}</td><td>{r.reached?'TP'+r.reached:'—'}</td><td>{price(r.sell)}</td><td>{money(r.pnl)}</td></tr>)}</tbody></table></div>
 {!rows.length&&<p>{tr('ไม่มีรายการในกลุ่มนี้','No records in this group')}</p>}
 <div className="meta-nav my-3"><button disabled={!i} onClick={()=>move(i-1)}>{tr('ก่อนหน้า','Previous')}</button> {i+1} / {pages} <button disabled={i+1>=pages} onClick={()=>move(i+1)}>{tr('ถัดไป','Next')}</button></div>
 <p className="hint">{tr('ตรวจทุก 5 นาที ข้ามเศษนาทีแรก แท่งราคาไม่ยืนยันคิวหรือสเปรดจริง หยุดประเมินเมื่อข้อมูลขาด ไม่ส่งคำสั่งย้อนหลัง ผลรวมรายแผนไม่มีพอร์ตร่วม','Reviewed every 5 minutes. Partial first minute omitted. Candles cannot verify fills or spread. Gaps halt replay. No backdated orders or shared portfolio.')}</p></section></main>
}
