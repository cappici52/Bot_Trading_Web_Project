import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Window={start:number;end:number;raised:boolean;censored:boolean;net:number}
type Method={net:number;dd:number;stress:number;costs:number;closed:number;losses:number;mean:number|null;worst:number|null;events:Window[];lower?:number;failures?:string[]}
type Panel={symbol:string;start:number;n:number;total:number;methods:Record<string,Method>}
type Report={passed:boolean;panels:Panel[]}

export default function Phase53(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [asset,select]=useState('SOLUSDT')
 const [mode,choose]=useState('confirmed')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase53',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x?:number|null,n=2)=>x==null?'—':f(x*100,n)+'%'
 const value=(x:number,n=2)=><span className={x<0?'text-red-400':'h-up'}>{pct(x,n)}</span>
 const names:Record<string,string>={base:tr('เดิม Phase 52','Phase 52'),price:tr('ดูราคา','Price only'),confirmed:tr('ยืนยันด้วยปริมาณและแรงซื้อ','Volume and flow confirmation')}
 const reasons:Record<string,string>={coverage:tr('ข้อมูลต่ำกว่า 90%','Coverage below 90%'),count:tr('ครบไม่ถึง 30 ช่วง','Under 30 complete windows'),net:tr('ผลสุทธิไม่ผ่าน','Net hurdle missed'),stress:tr('ต้นทุนสูงไม่ผ่าน','Stress hurdle missed'),dd:tr('ลดลงจากยอดมากขึ้น','Deeper drawdown'),bound:tr('หลักฐานยังไม่ชัดเจน','Inconclusive lower bound')}
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const p=report?.panels.find(x=>x.symbol===asset)
 const s=p?.methods[mode]
 const coin=(x:string)=>x.replace('USDT','')
 const date=(i:number)=>new Date((p?.start??0)+i*86400000).toISOString().slice(0,10)
 const button=(on:boolean)=>on?'!text-emerald-300 !border-emerald-400 !bg-emerald-950':''
 const modes=['price','confirmed']
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">USDT · 53</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('ซื้อกลับหลังขายหมด','Re-entry after moving to cash')}</h1>
 <p>{tr('ข้อมูลย้อนหลัง 8 เหรียญ · ทุนจำลอง 10,000 USDT ต่อวิธี · ไม่มีคำสั่งซื้อขาย','Eight historical assets · 10,000 USDT per method · No orders')}</p></div></div>
 {!report||!p||!s?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{tr('ช่วงซื้อกลับก่อนกฎเดิม','Early re-entry windows')}</h2>
 <div className="grid gap-3 my-4 md:grid-cols-2">
 {modes.map(k=>{
 const events=report.panels.flatMap(x=>x.methods[k].events)
 const closed=events.filter(e=>!e.censored)
 const losses=closed.filter(e=>e.net<0).length
 return <div key={k} className="p-4 rounded-lg border border-slate-700">
 <strong>{names[k]}</strong>
 <div className="my-2 text-xl">{tr('ขาดทุน','Losses')} {losses} / {closed.length} · {pct(closed.length?losses/closed.length:null)}</div>
 <div className="h-2 bg-slate-700 rounded overflow-hidden"><div className="h-full bg-rose-400" style={{width:(closed.length?100*losses/closed.length:0)+'%'}}/></div>
 <p className="hint">{tr('ตัดช่วงที่ข้อมูลไม่ครบ','Incomplete windows excluded')} · {events.length-closed.length}</p></div>})}</div>
 <p className="gold">{report.passed?tr('ผ่านเกณฑ์ย้อนหลัง','Historical criteria met'):tr('กฎยืนยันยังไม่ผ่านครบทุกเหรียญ · คงการทดลองเดิม','Confirmation criteria unmet · Existing studies unchanged')}</p>
 <p className="hint">{tr('นับเฉพาะเวลาที่กฎเดิมยังถือเงินสด สิ้นสุดเมื่อขายออกหรือกลับสู่กฎปกติ ช่วงของต่างเหรียญอาจตรงกัน','Only while the baseline stays in cash. Ends at exit or return to the normal policy. Dates may overlap across assets.')}</p>
 </section>
 <section className="panel panel-pad"><h2>{tr('ผลพอร์ตสุทธิสะสม','Compounded portfolio returns')}</h2>
 <div className="table-scroll"><table>{head([tr('เหรียญ','Coin'),tr('วันครบ','Matched days'),...Object.values(names),tr('ยืนยันเทียบเดิม (จุด)','Confirmed vs base (pp)')])}
 <tbody>{report.panels.map(a=><tr key={a.symbol} className={a===p?'bg-emerald-950':''}>
 <td><button onClick={()=>select(a.symbol)} className={button(a===p)}>{coin(a.symbol)}</button></td><td>{a.n} / {a.total}</td>
 {Object.keys(names).map(k=><td key={k}>{pct(a.methods[k].net)}</td>)}<td>{f((a.methods.confirmed.net-a.methods.base.net)*100,2)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('เลือกเหรียญเพื่อดูรายละเอียด · BTC ETH SOL BNB ปี 2022–25 · XRP LTC ปี 2019–20 · ONT RVN ปี 2023–25 เทียบภายในแถวเดียวกัน','Select a coin for details · BTC ETH SOL BNB 2022–25 · XRP LTC 2019–20 · ONT RVN 2023–25. Compare within each row.')}</p></section>
 <section className="panel panel-pad"><h2>{coin(asset)} · {date(0)} – {date(p.total)}</h2>
 <div className="table-scroll"><table>{head([tr('วิธี','Method'),tr('ต้นทุน USDT','Costs USDT'),tr('สุทธิ','Net'),tr('สุทธิเมื่อต้นทุน ×1.5','Net at 1.5× costs'),tr('ลดลงสูงสุด','Max drawdown'),tr('ช่วงซื้อกลับเฉลี่ย','Mean window'),tr('ช่วงแย่สุด','Worst window')])}
 <tbody>{Object.entries(p.methods).map(([k,a])=><tr key={k}><td>{names[k]}</td><td>{f(a.costs,2)}</td><td>{value(a.net)}</td><td>{pct(a.stress)}</td><td>{pct(a.dd)}</td><td>{pct(a.mean,3)}</td><td>{pct(a.worst,3)}</td></tr>)}</tbody></table></div>
 <div className="flex flex-wrap gap-2 my-3">{modes.map(k=><button key={k} aria-pressed={mode===k} className={button(mode===k)} onClick={()=>choose(k)}>{names[k]}</button>)}</div>
 <p>{tr('ขาดทุน / ช่วงครบ','Losses / complete')} · {s.losses} / {s.closed} · {tr('ขอบล่างผลต่างเฉลี่ยรายวันเทียบเดิม','Lower bound vs baseline per day')} {pct(s.lower,4)}</p>
 <p className="gold">{s.failures?.map(k=>reasons[k]).join(' · ')||tr('ผ่านเกณฑ์เหรียญนี้','Asset criteria met')}</p>
 <details className="my-3"><summary className="cursor-pointer">{tr('ดูแต่ละช่วงซื้อกลับ','Inspect individual windows')} ({s.events.length})</summary>
 <div className="table-scroll"><table>{head([tr('เริ่ม','Start'),tr('สิ้นสุด','End'),tr('เพิ่มเป้า 20%','Raised target to 20%'),tr('ผลช่วงนี้','Window return')])}
 <tbody>{s.events.map(e=><tr key={e.start}><td>{date(e.start)}</td><td>{date(e.end)}</td><td>{e.raised?tr('ใช่','Yes'):'—'}</td><td>{e.censored?tr('ข้อมูลไม่ครบ','Incomplete'):value(e.net,3)}</td></tr>)}</tbody></table></div></details>
 <p className="hint">{tr('ผลพอร์ตรวมการปรับสถานะหลังจบช่วงซื้อกลับด้วย ต้นทุนขาละ 0.15% และ 0.225% เมื่อทดสอบต้นทุนสูง','Portfolio results include later adjustments. Costs are 0.15% per side or 0.225% under stress.')}</p></section>
 <section className="panel panel-pad"><h2>{tr('เงื่อนไขซื้อกลับ','Re-entry conditions')}</h2>
 <p>{tr('ขายหมดแล้วรอ 24 ชม. ระหว่างยังเป็นขาลง ให้ลองครั้งเดียวเมื่อราคาปิดสูงกว่าค่าเฉลี่ย 24 ชั่วโมงและสูงกว่าเมื่อ 24 ชั่วโมงก่อน กฎยืนยันต้องมีปริมาณ 24 ชั่วโมงสูงกว่าค่าเฉลี่ย 6 วันก่อนหน้าและแรงซื้อสุทธิชั่วโมงล่าสุดเป็นบวก','Wait 24 hours after exiting. Try once per downtrend when the last close exceeds its 24-hour average and the close 24 hours earlier. Confirmation also requires above-average 24-hour volume vs the preceding six days and positive net hourly buying.')}</p>
 <p>{tr('ตั้งเป้า 10% เพิ่มเป็น 20% เมื่อราคาปิดสูงกว่าตอนให้สัญญาณ ขายเมื่อปิดไม่เกินค่าเฉลี่ย ใช้เพดานความผันผวนเดิมและประเมินทุกวัน 19:00 น. ไทย','Target 10%, then 20% if the close exceeds the signal close. Exit at or below the average. Keep the volatility cap and evaluate daily at 12:00 UTC.')}</p>
 <p className="hint">{tr('ใช้ข้อมูลที่เคยทดสอบแล้ว ผลย้อนหลังไม่ยืนยันผลในอนาคต','Reused historical data. Future performance remains unknown.')}</p></section>
 </>}
 </main>
}
