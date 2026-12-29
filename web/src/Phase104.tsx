import {useState} from 'react'
import {useLocale} from './locale'

type Score={n:number;wins:number;net:number|null;double:number|null}
type Profile={winners:number;wins:number;others:number;losses:number}
type Study={scores:Record<string,Score>;profiles:Record<string,Profile>}
export type Audit104={running:boolean;history:Record<string,Study>;noon:Record<string,{counts:Record<string,number>;score:Score}>}

export function Phase104({data,symbol}:{data?:Audit104;symbol:string}){
 const [pool,setPool]=useState(true)
 const {language,format}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const pct=(x?:number|null)=>x==null?'—':format(x*100,3)+'%'
 const ratio=(n:number,total:number)=>total?pct(n/total):'—'
 const key=pool?'ALL':symbol
 const study=data?.history[key]
 const noon=data?.noon[key]
 const filters:Record<string,string>={volume:tr('ปริมาณ','Volume'),buy:tr('แรงซื้อ','Taker buys'),wick:tr('ตำแหน่งปิด','Close location'),btc:tr('ภาวะ BTC','BTC regime'),decay:tr('สุทธิ 20 ครั้ง','Rolling 20')}
 const row=(id:string,title:string)=>{
  const x=study?.scores[id]
  return <tr key={id}><td>{title}</td><td>{x?.n??0}</td><td>{x?ratio(x.wins,x.n):'—'}</td>
   <td className={x?.net?x.net>0?'positive':'negative':''}>{pct(x?.net)}</td><td>{pct(x?.double)}</td></tr>
 }
 const table=(items:Record<string,string>)=><div className="rank100"><table><thead><tr>
  <th>{tr('วิธี','Variant')}</th><th>N</th><th>{tr('ชนะ','Win rate')}</th><th>{tr('สุทธิ/ครั้ง','Mean net')}</th><th>{tr('ต้นทุน 2 เท่า','Double cost')}</th>
 </tr></thead><tbody>{Object.entries(items).map(([id,title])=>row(id,title))}</tbody></table></div>
 const count=(ids:string[])=>ids.reduce((n,id)=>n+(noon?.counts[id]??0),0)
 return <details className="panel panel-pad lab100">
  <summary>104 · {tr('เปรียบเทียบจุดเข้า จุดออก และตัวกรอง','Entries, exits and filters')} · {tr('รอบเที่ยง','Noon')} {data?.running?tr('ระบบทำงาน','Worker online'):tr('ไม่พร้อม','Unavailable')}</summary>
  <div className="desk-row"><button aria-pressed={pool} onClick={()=>setPool(true)}>{tr('รวม 20 เหรียญ','All 20 coins')}</button>
   <button aria-pressed={!pool} onClick={()=>setPool(false)}>{symbol}</button></div>
  <h3>{tr('ผลสดแยก · เริ่ม 12:00–12:59 น. ไทย','Separate forward run · Starts 12:00–12:59 Bangkok')}</h3>
  <p>{tr('รอ / เปิด / ปิด / ขาดช่วง','Waiting / open / closed / gaps')} · {count(['waiting','ready'])} / {count(['open','closing'])} / {noon?.score.n??0} / {count(['gap'])} · {tr('สุทธิ/ครั้ง','Mean net')} {pct(noon?.score.net)}</p>
  <p className="hint">{tr('เริ่มเมื่อฟีดพร้อมในช่วงเที่ยง ใช้แท่งยืนยันใหม่เท่านั้น ปิดเครื่องระหว่างติดตามจะเกิดช่องว่าง','Starts on fresh quotes within the window. Only new confirmation bars count. Shutdown interrupts tracking.')}</p>
  {!study?<p>{tr('ผลย้อนหลังไม่พร้อม','Replay unavailable')}</p>:<>
   <h3>{tr('ย้อนหลัง · ม.ค. 2022 – ก.ค. 2025','Replay · Jan 2022 – Jul 2025')}</h3>
   <p className="hint">{tr('ข้อมูลเดิมเพื่อวิจัย · แยกแต่ละเทรด อาจทับซ้อนกัน · ไม่ใช่ผลตอบแทนพอร์ต','Reused research data · Individual trades can overlap · Not portfolio returns')}</p>
   {table({exitBase:tr('ออกตามเดิม','Original exit'),fixed1:'TP 1R',fixed2:'TP 2R',trail24:tr('เลื่อน SL สูงสุด 24 ชม.','Trail up to 24h')})}
   {table({opportunity:tr('โอกาสทั้งหมด','Opportunities'),matched:tr('เข้าเดิมเฉพาะที่ย่อ','Original on matched setups'),retest:tr('รอย่อแล้วยืนเหนือแนวเดิม','Retest and reclaim')})}
   <details><summary>{tr('แยกตัวกรองและลักษณะเทรดที่ชนะ','Filter effects and winning trades')}</summary>
    {table({base:tr('ไม่กรอง','Unfiltered'),all:tr('ครบทุกข้อ','All filters'),...filters,
     ...Object.fromEntries(Object.entries(filters).map(([k,v])=>['omit_'+k,tr('ใช้ทุกข้อยกเว้น ','All except ')+v]))})}
    <div className="rank100"><table><thead><tr><th>{tr('เงื่อนไข','Condition')}</th><th>{tr('พบในกลุ่มชนะ','Among wins')}</th><th>{tr('พบในกลุ่มไม่ชนะ','Among non-wins')}</th></tr></thead>
    <tbody>{Object.entries(study.profiles).map(([k,p])=><tr key={k}><td>{filters[k]}</td><td>{ratio(p.winners,p.wins)}</td><td>{ratio(p.others,p.losses)}</td></tr>)}</tbody></table></div>
   </details>
  </>}
 </details>
}
