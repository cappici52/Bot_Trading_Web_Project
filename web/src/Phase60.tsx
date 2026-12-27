import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Position={symbol:string;qty:number;due:number|null;amount:number;entered:number;bid:number|null}
type Account={cash:number;value:number|null;positions:Position[];closed:number;wins:number}
type Trade={book:string;symbol:string;entered:number;ask:number;exited:number|null;bid:number|null;pnl:number|null}
type Report={at:number;start:number;slot:number;end:number;paused:boolean;trained:boolean;error:boolean;capital:number;fresh:string[];missing:string[];books:Record<string,Account>;recent:Trade[];plan:null|{targets:Record<string,string[]>;missing:string[]}}

export default function Phase60(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [r,set]=useState<Report|null>()
 useEffect(()=>{
  const c=new AbortController()
  let timer:number
  async function poll(){
   try{
    const res=await fetch('/api/phase60',{cache:'no-store',signal:AbortSignal.any([c.signal,AbortSignal.timeout(5000)])})
    if(!res.ok)throw Error()
    const data=await res.json()
    if(!c.signal.aborted)set(data)
   }catch{if(!c.signal.aborted)set(null)}
   if(!c.signal.aborted)timer=window.setTimeout(poll,3000)
  }
  poll()
  return ()=>{c.abort();clearTimeout(timer)}
 },[])
 const time=(t:number)=>new Date(t).toLocaleString('en-GB',{timeZone:'Asia/Bangkok',hour12:false})
 const names:Record<string,string>={A:tr('กลับสู่ค่าเฉลี่ย','Mean reversion'),B:'Logistic Regression',C:'Gradient Boosting',D:tr('จำกัดเงินลงทุน 25%','25% exposure cap'),E:tr('ซื้อแล้วถือ BTC','BTC buy and hold')}
 const symbols=(s:string[])=>s.map(x=>x.replace(/USDT$/,'')).join(', ')||'—'
 const head=(labels:string[])=><thead><tr>{labels.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const number=(v:number|null,d=2)=>v===null?'—':f(v,d)
 const profit=(v:number|null)=><span className={v==null?'':v<0?'text-red-400':'h-up'}>{number(v)}</span>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">FORWARD · 60</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('ทดลองสด 5 พอร์ตจำลอง','Five forward paper portfolios')}</h1>
 <p>Binance Spot · {tr('เงินจำลองเท่านั้น · เวลาไทย','Simulated funds only · Bangkok time')}</p></div></div>
 {!r?<p>{r===null?tr('ข้อมูลไม่พร้อม','Data unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <div className="grid gap-3 mb-4 sm:grid-cols-2 lg:grid-cols-3">
 <div><p>{tr('ราคาเสนอสด','Fresh quotes')}</p><b className="text-xl">{r.fresh.length} / {r.fresh.length+r.missing.length}</b><p>{time(r.at)}</p></div>
 <div><p>{tr('สถานะการทดลอง','Study status')}</p><b className="text-xl">{r.paused?tr('พักอยู่','Paused'):r.error?tr('เตรียมข้อมูลไม่สำเร็จ','Preparation failed'):!r.trained?tr('กำลังสร้างโมเดล','Loading models'):!r.fresh.length?tr('รอราคา','Waiting for quotes'):r.at>=r.slot?tr('อยู่ในรอบเข้า','Entry window'):tr('รอรอบเข้า','Awaiting entry')}</b><p>{tr('เริ่มเก็บผล','Started')} · {time(r.start)}</p></div>
 <div><p>{tr('เปิดรอบซื้อ','Entry opens')}</p><b>{time(r.slot)}</b><p>{tr('สิ้นสุด','Until')} · {time(r.end)}</p></div></div>
 {r.missing.length>0&&<p className="gold">{tr('ราคาไม่พร้อม','Quotes unavailable')} · {symbols(r.missing)}</p>}
 <h2>{tr('ทุนตั้งต้นต่อพอร์ต','Starting capital per portfolio')} · {f(r.capital,0)} USDT</h2>
 <div className="table-scroll"><table>{head([tr('พอร์ต','Portfolio'),tr('มูลค่า','Value'),tr('กำไรสุทธิ ณ Bid','P&L at bid'),tr('เงินสด','Cash'),tr('ถืออยู่','Held'),tr('ชนะ / ปิด','Won / closed'),tr('เป้าหมายรอบนี้','Round targets')])}
 <tbody>{Object.entries(r.books).map(([k,b])=><tr key={k}><td>{k} · {names[k]}</td><td>{number(b.value)}</td><td>{profit(b.value===null?null:b.value-r.capital)}</td><td>{number(b.cash)}</td><td>{symbols(b.positions.map(p=>p.symbol))}</td><td>{b.wins} / {b.closed}</td><td>{k==='E'&&b.positions.length?'HOLD':r.plan?symbols(r.plan.targets[k]):tr('รอแผน','Pending')}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ใช้แท่งปิดวันอาทิตย์ UTC เตรียมแผนวันจันทร์ ซื้อวันอังคาร 07:00 ถึงก่อนเที่ยงคืน ขาย A–D รอบถัดไปเมื่อมีราคาสด พลาดรอบแล้วไม่ซื้อย้อนหลัง ต้นทุนขาละ 0.15% และส่วนต่าง Bid/Ask','Sunday UTC close, Monday plan. Tuesday entries from 07:00 until midnight. A–D exit next round on fresh bids. No catch-up buys. 0.15% per side plus bid/ask spread.')}</p>
 {r.plan&&r.plan.missing.length>0&&<p className="gold">{tr('ข้ามในแผน','Excluded from plan')} · {symbols(r.plan.missing)}</p>}</section>
 <section className="panel panel-pad mt-4"><h2>{tr('สถานะที่เปิดอยู่','Open positions')}</h2>
 {!Object.values(r.books).some(b=>b.positions.length)?<p>{tr('ทุกพอร์ตถือเงินสด','All portfolios in cash')}</p>:<div className="table-scroll"><table>{head([tr('พอร์ต','Book'),tr('เหรียญ','Asset'),tr('จำนวน','Quantity'),'Bid',tr('เงินลงทุน','Cost'),tr('กำหนดขาย','Due')])}
 <tbody>{Object.entries(r.books).flatMap(([k,b])=>b.positions.map(p=><tr key={k+p.symbol}><td>{k}</td><td>{p.symbol}</td><td>{f(p.qty,8)}</td><td>{number(p.bid,8)}</td><td>{f(p.amount,2)}</td><td>{p.due?time(p.due):'HOLD'}</td></tr>))}</tbody></table></div>}
 <p>{tr('หากขาดราคาสดแม้แต่เหรียญเดียวที่ถือ จะไม่แสดงมูลค่ารวมของพอร์ตนั้น','Portfolio value is unavailable if any held asset lacks a fresh bid.')}</p></section>
 <section className="panel panel-pad mt-4"><h2>{tr('รายการจำลองล่าสุด','Recent paper trades')}</h2>
 {!r.recent.length?<p>{tr('ยังไม่มีรายการ','No trades yet')}</p>:<div className="table-scroll"><table>{head([tr('พอร์ต','Book'),tr('เหรียญ','Asset'),tr('เวลาซื้อ','Entry'),'Ask',tr('เวลาขาย','Exit'),'Bid',tr('กำไรสุทธิ','Net P&L')])}
 <tbody>{r.recent.map(t=><tr key={t.book+t.symbol+t.entered}><td>{t.book}</td><td>{t.symbol}</td><td>{time(t.entered)}</td><td>{number(t.ask,8)}</td><td>{t.exited?time(t.exited):'—'}</td><td>{number(t.bid,8)}</td><td>{profit(t.pnl)}</td></tr>)}</tbody></table></div>}
 <p className="gold">{tr('เพื่อวิจัยเท่านั้น โมเดลทั้งสองยังไม่ผ่านเกณฑ์ Phase 59','Research only. Neither model passed Phase 59.')}</p></section>
 </>}</main>
}
