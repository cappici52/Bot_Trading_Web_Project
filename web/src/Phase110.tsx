import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './performance100.css'
import './phase108.css'
import './phase109.css'

type Fill = {
 symbol:string; start:number; end:number; rank:number; market:string; reason:string
 entry:number; exit:number; group:string; units3:number; units5:number
 cost3:number; cost5:number; net3:number; net5:number
}
type Study = {version:number; trades:Fill[]; capital:number; intervals:Record<string,number[]>}
type Dimension = 'group'|'rank'|'symbol'|'market'|'reason'|'year'
function totals(rows:Fill[]){
 const sum=(key:'net3'|'net5'|'cost3'|'cost5')=>rows.reduce((n,r)=>n+r[key],0)
 const net3=sum('net3'),net5=sum('net5'),cost3=sum('cost3'),cost5=sum('cost5')
 return {net3,net5,cost3,cost5,gap:net5-net3,n3:rows.filter(r=>r.units3).length,n5:rows.filter(r=>r.units5).length}
}
const utc=(ms:number)=>new Date(ms).toISOString().slice(0,16).replace('T',' ')

export default function Phase110(){
 const {language,setLanguage,format}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,setData]=useState<Study>()
 const [failed,fail]=useState(false)
 const [dim,change]=useState<Dimension>('group')
 const [added,filter]=useState(false)
 const [key,select]=useState('')
 useEffect(()=>{
  const controller=new AbortController()
  fetch('/study110.json',{signal:controller.signal,cache:'no-store'}).then(async response=>{
   if(!response.ok)throw Error()
   const study:Study=await response.json()
   if(study.version!==1||!study.trades?.length||!study.intervals?.['7'])throw Error()
   if(!controller.signal.aborted)setData(study)
  }).catch(()=>{if(!controller.signal.aborted)fail(true)})
  return ()=>controller.abort()
 },[])
 const labels:Record<Dimension,string>={group:tr('เทียบเทรด','Matched trades'),rank:tr('อันดับ','Rank'),symbol:tr('เหรียญ','Coin'),
  market:tr('สภาวะ BTC','BTC regime'),reason:tr('เหตุผลออก','Exit reason'),year:tr('ปีที่เข้า','Entry year')}
 const names:Record<string,string>={shared:tr('เข้าทั้งคู่','Shared'),added:tr('เพิ่มอันดับ 4–5','Added ranks 4–5'),
  only3:tr('เฉพาะ Top 3','Top 3 only'),only5:tr('เฉพาะ Top 5 ในอันดับ 1–3','Top 5 only at ranks 1–3'),
  sl:tr('ตัดขาดทุน','Stop'),target:tr('ถึงเป้า','Target'),time:tr('หมดเวลา','Timeout'),
  strong:tr('ขึ้นแรง','Strong'),up:tr('ขาขึ้น','Up'),range:tr('ในกรอบ','Range')}
 const money=(v:number)=><b className={v>0?'positive':v<0?'negative':''}>{format(v)}</b>
 const rows=(data?.trades??[]).filter(r=>!added||r.group==='added')
 const groups=new Map<string,Fill[]>()
 for(const r of rows){
  const k=dim==='year'?utc(r.start).slice(0,4):String(r[dim])
  if(!groups.has(k))groups.set(k,[])
  groups.get(k)!.push(r)
 }
 const parts=Array.from(groups,([id,list])=>({id,...totals(list)})).sort((a,b)=>a.gap-b.gap)
 const all=totals(rows)
 const details=key?groups.get(key)??[]:rows
 const title=(items:string[])=> <thead><tr>{items.map(i=><th key={i}>{i}</th>)}</tr></thead>
 const cells=(v:ReturnType<typeof totals>)=><><td>{v.n3} / {v.n5}</td><td>{money(v.net3)}</td><td>{money(v.net5)}</td>
  <td>{format(v.gap+v.cost5-v.cost3)}</td><td>{format(v.cost5-v.cost3)}</td><td>{money(v.gap)}</td></>
 return <main className="offline108 study109">
  <header className="desk-row"><div><small>PAPER DESK · 110</small><h1>{tr('ทำไม Top 5 ตามหลัง Top 3','Why Top 5 trailed Top 3')}</h1></div>
   <button onClick={()=>setLanguage(language==='th'?'en':'th')}>{language==='th'?'English':'ไทย'}</button></header>
  <a href={'?study=109&lang='+language}>← {tr('กลับไปดูอันดับรายวัน','Daily rankings')} · 109</a>
  <div><a href={'?study=111&lang='+language}>111 · {tr('คัดจุดเข้าเทรด','Entry quality filter')} →</a></div>
  <p className="hint">{tr('ย้อนหลังเท่านั้น · 40 เหรียญ · ม.ค. 2022 – ก.ค. 2025 · ทุนพอร์ตละ','Historical only · 40 coins · Jan 2022 – Jul 2025 · Initial capital each')} {data?format(data.capital):'…'} USDT</p>
  {data?<section className="panel panel-pad lab100">
   <h2>{added?tr('ผลเฉพาะอันดับ 4–5','Ranks 4–5 only'):tr('ส่วนต่างสุทธิทั้งพอร์ต','Full portfolio difference')} · {money(all.gap)} USDT</h2>
   <p>{tr('ทุกส่วนต่างคำนวณจาก Top 5 ลบ Top 3 โดยหักต้นทุนเพิ่มออกจากส่วนต่างก่อนต้นทุน เทรดที่เข้าทั้งคู่มีขนาดสถานะต่างกันได้','Differences are Top 5 minus Top 3. Subtract extra costs from the gross gap. Shared trades can have different sizes.')}</p>
   <label><input type="checkbox" checked={added} onChange={e=>{filter(e.target.checked);select('')}}/> {tr('ดูเฉพาะเทรดอันดับ 4–5 ที่เพิ่มมา','Isolate added ranks 4–5')}</label>
   <div className="desk-row">{(Object.keys(labels) as Dimension[]).map(d=><button key={d} aria-pressed={dim===d} onClick={()=>{change(d);select('')}}>{labels[d]}</button>)}</div>
   <div className="rank100"><table>{title([labels[dim],tr('เทรด 3 / 5','Trades 3 / 5'),tr('สุทธิ Top 3','Top 3 net'),tr('สุทธิ Top 5','Top 5 net'),tr('ต่างก่อนต้นทุน','Gross gap'),tr('ต้นทุนเพิ่ม','Extra costs'),tr('ต่างสุทธิ','Net gap')])}
   <tbody>{parts.map(v=><tr key={v.id}><td><button aria-pressed={key===v.id} onClick={()=>select(key===v.id?'':v.id)}>{names[v.id]??v.id}</button></td>{cells(v)}</tr>)}</tbody>
   <tfoot><tr><td>{tr('รวม','Total')}</td>{cells(all)}</tr></tfoot></table></div>
   <p className="hint">{tr('กดชื่อกลุ่มเพื่อกรองรายการด้านล่าง กดซ้ำเพื่อยกเลิก · ราคาเข้าออกก่อนต้นทุน · เวลา UTC','Select a group to filter the ledger. Select again to clear. Prices before costs · UTC')}</p>
   <h3>{names[key]??(key||tr('รายการทั้งหมด','All rows'))} · {details.length}</h3>
   <div className="rank100"><table>{title([tr('เหรียญ','Coin'),labels.rank,labels.market,tr('เวลาเข้า','Entered'),tr('ราคาเข้า','Entry'),tr('เวลาออก','Exited'),tr('ราคาออก','Exit'),labels.reason,...['3','5'].flatMap(n=>[tr('จำนวน ','Units ')+n,tr('ต้นทุน ','Costs ')+n,tr('สุทธิ ','Net ')+n])])}
   <tbody>{details.map(r=><tr key={r.symbol+r.start}><td>{r.symbol}</td><td>{r.rank}</td><td>{names[r.market]}</td><td>{utc(r.start)}</td><td>{r.entry}</td><td>{utc(r.end)}</td><td>{Number(r.exit.toPrecision(12))}</td><td>{names[r.reason]}</td>
    <td>{r.units3?format(r.units3,6):'—'}</td><td>{r.units3?format(r.cost3):'—'}</td><td>{r.units3?money(r.net3):'—'}</td>
    <td>{r.units5?format(r.units5,6):'—'}</td><td>{r.units5?format(r.cost5):'—'}</td><td>{r.units5?money(r.net5):'—'}</td></tr>)}</tbody></table></div>
   <h3>{tr('ความไม่แน่นอนของผลต่างทั้งพอร์ต · ไม่เปลี่ยนตามตัวกรอง','Full portfolio uncertainty · independent of filters')}</h3>
   {Object.entries(data.intervals).map(([days,[lo,,hi]])=><p key={days}>{days} {tr('วัน','days')} · 95% · {format(lo*100)} {tr('ถึง','to')} {format(hi*100)} {tr('จุดเปอร์เซ็นต์','percentage points')}</p>)}
   <p className="hint">{tr('สุ่มชุดวันติดกันในช่วงเดียวกันให้ทั้งสองพอร์ต 2,000 รอบ ช่วงที่คร่อมศูนย์ยังแยกความได้เปรียบจากความผันผวนได้ไม่ชัด ใช้ข้อมูลเดิมที่เห็นผลแล้ว','2,000 paired block bootstrap samples of daily returns. Intervals spanning zero leave the advantage uncertain. This reuses previously reviewed history.')}</p>
  </section>:<p>{failed?tr('ไม่มีรายงานในเครื่อง · รัน python -m server.phase110 แล้ว build เว็บอีกครั้ง','Missing local report · run python -m server.phase110 and rebuild'):tr('กำลังโหลด…','Loading…')}</p>}
 </main>
}
