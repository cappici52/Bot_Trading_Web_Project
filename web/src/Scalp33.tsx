import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Metric={n:number;rejected:number;wins?:number;gross?:number;book?:number;net?:number;stress?:number;days?:number;ci?:number[];dayMean?:number}
type Size={probes?:{n:number;arrival:number;book:number};windows:Record<string,Record<string,Metric>>}
type Row={n:number;paired:number;invalid:number;gaps:number;spread:number;first:number;last:number;failed:string[];sizes:Record<string,Size>}
type Report={at:number;review:boolean;rows:Record<string,Row|null>}

export default function Scalp33(){
 const {language,setLanguage,format:f,timestamp}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [d,set]=useState<Report>(),[error,fail]=useState(false)
 const [size,choose]=useState('1000'),[hold,period]=useState('1'),[asset,pick]=useState('BTCUSDT')
 useEffect(()=>{
  const c=new AbortController()
  let timer=0
  async function load(){
   try{
    const resp=await fetch('/api/scalp33',{signal:c.signal,cache:'no-store'})
    if(!resp.ok)throw Error()
    const report=await resp.json()
    if(!c.signal.aborted){set(report);fail(false)}
   }catch{if(!c.signal.aborted){set(undefined);fail(true)}}
   if(!c.signal.aborted)timer=window.setTimeout(load,61000)
  }
  void load()
  return ()=>{c.abort();clearTimeout(timer)}
 },[])
 const unavailable=tr('ข้อมูลไม่พร้อม','Unavailable')
 const names:Record<string,string>={
  all:tr('ทุกช่วง','Unfiltered'),book:tr('ฝั่งซื้อในสมุดคำสั่ง','Bid imbalance'),
  flow:tr('แรงซื้อเชิงรุก','Taker buying'),both:tr('ทั้งสองเงื่อนไข','Both filters'),
  current:tr('ข้อมูลล่าสุดภายใน 3 นาที','Latest within 3 min'),paired:tr('จับคู่ครบ 95%','95% matched'),
  observations:tr('300 ตัวอย่าง','300 observations'),days:tr('อย่างน้อย 5 วัน','At least 5 days'),
  depth:tr('ปริมาณครบทุกครั้ง','Sufficient depth'),costs:tr('สุทธิเป็นบวก','Positive net'),stress:tr('ต้นทุนเพิ่มแล้วยังบวก','Positive stress'),
  lower:tr('ขอบล่างเป็นบวก','Positive lower bound'),probes:tr('มีผลวัดความหน่วง','Latency observations')}
 const row=d?.rows[asset],current=row?.sizes[size],probe=current?.probes,m=current?.windows[hold].both
 const bp=(v?:number)=>v==null?'—':f(v,3)
 function options(items:string[],selected:string,change:(x:string)=>void,unit:string){
  return <div className="flex flex-wrap gap-2">{items.map(s=><button key={s} aria-pressed={selected===s}
   className={'rounded-md border px-3 py-2 '+(selected===s?'h-up bg-teal-950':'border-slate-700')}
   onClick={()=>change(s)}>{s} {unit}</button>)}</div>
 }
 function table(first:string,rows:Record<string,Metric|undefined>){
  return <div className="table-scroll"><table>
  <thead><tr>{[first,'N',tr('ขนาดไม่พอ','Insufficient'),tr('กำไร / N','Wins / N'),tr('ราคากลาง','Midpoint'),
   tr('หลังสเปรดและผลกระทบ','After book costs'),tr('สุทธิ','Net'),tr('ต้นทุนค่าธรรมเนียม ×1.5','Fees ×1.5')].map(v=><th key={v}>{v}</th>)}</tr></thead>
  <tbody>{Object.entries(rows).map(([k,v])=><tr key={k}><td>{names[k]??k}</td>
  <td>{v?.n??'—'}</td><td>{v?.rejected??'—'}</td><td>{v?.n?v.wins+' / '+v.n:'—'}</td>
  <td>{bp(v?.gross)}</td><td>{bp(v?.book)}</td><td className={v?.net==null?'':v.net>0?'h-up':'h-down'}>{bp(v?.net)}</td><td>{bp(v?.stress)}</td></tr>)}</tbody></table></div>
 }
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">SCALPING · 33</span>
 <a href="/">← {tr('ศูนย์วิจัย','Research center')}</a><a href="/?day32">Day Trading ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>Phase 33 · {tr('ต้นทุน Scalping','Scalping costs')}</h1>
 <p>{tr('ประเมินข้อมูลย้อนหลังสูงสุด 7 วัน · ไม่มีการส่งคำสั่ง','Up to seven days of observations · No orders')}</p></div>
 <span className="hint">{d&&timestamp(d.at)}</span></div>
 {!d?<p>{error?unavailable:'…'}</p>:<>
 <section className="panel panel-pad">
 <strong className="gold">{d.review?tr('พร้อมตรวจซ้ำเพิ่มเติม','Ready for further review'):tr('ยังไม่ผ่านการคัดกรอง · งดเปิดบอต','Screening incomplete or failed · bot disabled')}</strong>
 <p>{tr('เกณฑ์หลักคงที่ 1,000 USDT ถือ 1 นาที ต้องผ่านทั้ง 3 คู่ · ปุ่มด้านล่างเปลี่ยนเฉพาะรายงาน','Fixed screen at 1,000 USDT for 1 minute across all three pairs. Controls only change the view.')}</p>
 <div className="desk-row">{options(['100','1000','10000'],size,choose,'USDT')}{options(['1','3','5'],hold,period,tr('นาที','min'))}</div>
 <h2>{tr('เมื่อทั้งสมุดคำสั่งและแรงซื้อสนับสนุนขาขึ้น','When both book and taker flow favor buyers')}</h2>
 {table(tr('คู่เหรียญ','Pair'),Object.fromEntries(Object.entries(d.rows).map(([s,v])=>[s,v?.sizes[size].windows[hold].both])))}
 <p className="hint">{tr('ผลเฉลี่ยต่อครั้ง หน่วย bp (1 bp = 0.01%) · ซื้อฝั่ง Ask ขายฝั่ง Bid ตามปริมาณ 10 ระดับ ค่าธรรมเนียมสมมติ 0.10% ต่อขา','Mean per observation in bp (1 bp = 0.01%). Buy at asks, sell at bids over ten levels. Assumed fee 0.10% per side.')}</p></section>
 <section className="panel panel-pad">
 {options(Object.keys(d.rows),asset,pick,'')}
 {!row||!current?<p>{unavailable}</p>:<>
 <dl className="hz-list">{[
 [tr('ภาพสมุดคำสั่ง','Snapshots'),String(row.n)],[tr('จับคู่แรงซื้อขาย','Matched flow'),String(row.paired)],
 [tr('ข้อมูลผิดปกติ','Invalid'),String(row.invalid)],[tr('ช่วงขาดตอน','Gaps'),String(row.gaps)],
 [tr('ค่ากลางสเปรด','Median spread'),bp(row.spread)+' bp'],[tr('ข้อมูลล่าสุด','Last sample'),timestamp(row.last)]
 ].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
 <p className="gold">{tr('เกณฑ์หลักที่ยังไม่ผ่าน','Unmet primary checks')} · {row.failed.map(k=>names[k]).join(' · ')||'—'}</p>
 {table(tr('ตัวกรอง','Filter'),current.windows[hold])}
 <p>{tr('ทั้งสองเงื่อนไข · จำนวนวัน','Both filters · Observed days')} {m?.days??0} · {tr('เฉลี่ยรายวันต่อครั้ง','Day-weighted mean')} {bp(m?.dayMean)} bp · 95% CI {m?.ci?m.ci.map(bpValue=>bp(bpValue)).join(' … ')+' bp':tr('ข้อมูลไม่พอ','Insufficient data')}</p>
 <p className="hint">{tr('แต่ละเงื่อนไขต้องมีความไม่สมดุลฝั่งซื้ออย่างน้อย 20% ใช้แรงซื้อขายนาทีที่ปิดแล้ว รอภาพถัดไปประมาณ 1 นาทีก่อนวัดราคาเข้า ตัดช่วงขาดตอนและปริมาณไม่พอออก','Each filter requires at least 20% buy imbalance. Uses closed-minute flow and the next snapshot for entry about a minute later. Gaps and insufficient size excluded.')}</p>
 <h2 className="mt-5">{tr('ข้อมูลแยกจาก Phase 20 · หน่วงอย่างน้อย 250 มิลลิวินาที','Separate Phase 20 probes · minimum 250 ms delay')}</h2>
 <p>{probe?'N '+probe.n+' · '+tr('ค่ากลางต้นทุนสมุดคำสั่งไปกลับ','Median round-trip book cost')+' '+bp(probe.book)+' bp · '+tr('ราคาเข้าต่างจาก Ask เดิม','Arrival vs original ask')+' '+bp(probe.arrival)+' bp':unavailable}</p>
 <p className="hint">{tr('ผลแยกนี้ไม่ได้บวกซ้ำในตาราง ข้อมูลรายนาทีไม่ยืนยันผลระดับวินาทีหรือการจับคู่จริง','Probes are not added again to the table. Minute snapshots cannot establish second-level performance or actual fills.')}</p>
 </>}</section></>}
 </main>
}
