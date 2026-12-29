import {useState} from 'react'
import {useLocale} from './locale'

type Score={n:number;wins:number;net:number|null;gross:number|null;stress:number|null;double:number|null}
type Row=Score & {years:Record<string,Score>;markets:Record<string,Score>;ci:number[]|null;perOpportunity:number|null;delta?:{mean:number|null;ci:number[]|null}}
export type Audit105={current?:Record<string,import('./retest106').Session106>;running:boolean;history:Record<string,Record<string,Row>>;forward:Record<string,{counts:Record<string,number>;score:Score}>}

export function Phase105({data,symbol}:{data?:Audit105;symbol:string}){
 const [pool,setPool]=useState(true)
 const [session,setSession]=useState('12')
 const {language,format}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const pct=(x?:number|null)=>x==null?'—':format(x*100,3)+'%'
 const ci=(x?:number[]|null)=>x?pct(x[0])+' … '+pct(x[1]):'—'
 const key=pool?'ALL':symbol
 const group=data?.history[key]
 const names:Record<string,string>={break:'Breakout',retest:'Retest',btc:'Retest + BTC'}
 const markets:Record<string,string>={range:tr('ออกข้าง','Range'),strong:tr('ขึ้นแรง','Strong rise'),up:tr('ขาขึ้น','Up'),down:tr('ขาลง','Down'),volatile:tr('ผันผวนสูง','Volatile')}
 function table(rows:Record<string,Score>,live=false){
  return <div className="rank100"><table><thead><tr>
   <th>{tr('ชุด','Group')}</th><th>N</th><th>{tr('ชนะ','Wins')}</th><th>{tr('ก่อนหัก','Gross')}</th><th>{tr('สุทธิ/ครั้ง','Mean net')}</th><th>1.5×</th><th>2×</th>
   {live&&<><th>{tr('รอ / เปิด','Waiting / open')}</th><th>{tr('ขาดช่วง','Gaps')}</th></>}
  </tr></thead><tbody>{Object.entries(rows).map(([id,x])=>{
    const c=data?.forward[[key,session,id].join('/')]?.counts
    return <tr key={id}><td>{names[id]??markets[id]??id}</td><td>{x?.n??0}</td><td>{x?.n?pct(x.wins/x.n):'—'}</td><td>{pct(x?.gross)}</td>
     {[x?.net,x?.stress,x?.double].map((n,i)=><td key={i} className={n?n>0?'positive':'negative':''}>{pct(n)}</td>)}
     {live&&<><td>{(c?.waiting??0)+(c?.ready??0)} / {(c?.open??0)+(c?.closing??0)}</td><td>{c?.gap??0}</td></>}</tr>
   })}</tbody></table></div>
 }
 return <details className="panel panel-pad lab100">
  <summary>105 · {tr('เปรียบเทียบ 3 แผน เป้า 2R · วิจัยเท่านั้น','Three 2R variants · Research only')} · {data?.running?tr('ระบบทำงาน','Worker online'):tr('ไม่พร้อม','Unavailable')}</summary>
  <div className="desk-row"><button aria-pressed={pool} onClick={()=>setPool(true)}>{tr('รวม 20 เหรียญ','All 20 coins')}</button>
    <button aria-pressed={!pool} onClick={()=>setPool(false)}>{symbol}</button></div>
  <h3>{tr('ผลสดแยกรอบเวลาไทย','Forward by Bangkok session')}</h3>
  <div className="desk-row">{['07','12'].map(t=><button key={t} aria-pressed={session===t} onClick={()=>setSession(t)}>{t}:00</button>)}</div>
  {data?table(Object.fromEntries(Object.keys(names).map(id=>[id,data.forward[[key,session,id].join('/')]?.score])),true):'—'}
  <p className="hint">{tr('นับเฉพาะผลที่ปิดครบ · Retest + BTC เลือกจาก Retest ที่ BTC ไม่ลงและไม่ผันผวนสูง ห้ามรวมยอด','Complete closes only · Retest + BTC is a subset excluding falling or volatile BTC. Do not sum rows.')}</p>
  <h3>{tr('ย้อนหลัง · ใช้ข้อมูลเดิมถึง ก.ค. 2025','Exploratory replay · Reused data through July 2025')}</h3>
  {group?<>{table(group)}
   <p className="hint">{tr('ต่อโอกาสนับครั้งที่ไม่เข้าเป็นศูนย์ · เทียบกับ Breakout · ช่วงความเชื่อมั่นจากการสุ่มซ้ำรายสัปดาห์','Skipped opportunities count as zero · Compared with Breakout · Weekly block bootstrap intervals')}</p>
   {Object.entries(group).map(([id,x])=><details key={id}>
    <summary>{names[id]} · 95% CI {ci(x.ci)} · {tr('สุทธิ/โอกาส','Net/opportunity')} {pct(x.perOpportunity)}</summary>
    <p>{tr('ขอบล่างปรับ 5 การทดสอบ','Lower bound adjusted for five tests')} {pct(x.ci?.[2])}</p>
    {x.delta&&<p>Δ {pct(x.delta.mean)} · 95% CI {ci(x.delta.ci)} · {tr('ขอบล่างปรับแล้ว','Adjusted lower bound')} {pct(x.delta.ci?.[2])}</p>}
    {table({...x.years,...x.markets})}
   </details>)}
   <p className="hint">{tr('ผลรายเหรียญและกลุ่มย่อยใช้สำรวจเท่านั้น ผลย้อนหลังไม่รับประกันกำไร','Coin and subgroup results are descriptive. Historical returns do not guarantee gains.')}</p>
  </>:<p>{tr('ผลย้อนหลังไม่พร้อม','Replay unavailable')}</p>}
 </details>
}
