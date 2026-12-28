import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Metrics={total:number;entered:number;closed:number;wins:number;losses:number;mean:number|null;positive:number;negative:number;pending:number;gaps:number}
type Summary=Metrics&{distinct:Metrics}
type Result={id:number;created:number;state:string;symbol:string;blocks:string[];rr:number;outcome:string;kept?:boolean;entered?:number;exited?:number;buy?:number;sell?:number;pnl?:number}
type Report={at:number;total:number;states:Record<string,number>;causes:Record<string,number>;entered:number;lowRR:number;wide:number;held:Summary;groups:Record<string,{all:Summary;only:Summary}>;results:Result[]}

export default function Phase69(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [unique,toggle]=useState(true)
 const [only,limit]=useState(true)
 const [filter,choose]=useState('held')
 useEffect(()=>{
  const c=new AbortController()
  let timer=0
  async function read(){
   try{
    const r=await fetch('/audit69.json',{cache:'no-store',signal:c.signal})
    if(!r.ok)throw Error()
    const data=await r.json()
    if(!c.signal.aborted)set(data)
   }catch{if(!c.signal.aborted)set(null)}
   if(!c.signal.aborted)timer=window.setTimeout(read,60000)
  }
  void read()
  return ()=>{c.abort();clearTimeout(timer)}
 },[])
 const labels:Record<string,string>={
  cost:tr('ต้นทุนและความเสี่ยง','Cost and risk'),flow:tr('แรงซื้อและสมุดคำสั่ง','Buying pressure and depth'),
  score:tr('คะแนนต่ำกว่า 70','Score below 70'),news:tr('ข่าว','News'),down:tr('ขาลง','Downtrend'),
  volatile:tr('ผันผวนสูง','Volatility'),btc:tr('BTC ลงแรง','BTC decline'),
  closed:tr('ปิดจำลอง','Simulated close'),gap:tr('ข้อมูลขาด','Missing bars'),pending:tr('รอข้อมูล','Pending'),
  cancel:tr('เลยกรอบก่อนเข้า','Invalidated'),expired:tr('หมดเวลา','Expired'),
  HOLD:tr('รอก่อน','Hold'),WAIT_CONFIRM:tr('รอยืนยัน','Awaiting confirmation'),INTERRUPTED:tr('ขาดช่วง','Interrupted'),
  TRACKING:tr('ติดตามอยู่','Tracking'),EXIT_PENDING:tr('รอออก','Exit pending'),CLOSED:tr('ปิดแล้ว','Closed'),
  CANCELLED:tr('ยกเลิก','Cancelled'),EXPIRED:tr('หมดอายุ','Expired'),held:tr('แผนรอก่อน','Hold plans'),
  kept:tr('เข้าไม่ซ้อน','Non-overlapping entries'),other:tr('ผ่านด่านแรก','Initially eligible')}
 const head=(items:string[])=><thead><tr>{items.map(k=><th key={k}>{k}</th>)}</tr></thead>
 const cash=(v?:number|null)=>v==null?'—':<span className={v<0?'h-down':v>0?'h-up':''}>{f(v,2)}</span>
 if(!report)return <main className="workspace">{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</main>
 const r=report,s=r.states
 const m=unique?r.held.distinct:r.held
 const lines=r.results.filter(x=>filter==='kept'?x.kept:filter==='other'?x.state!=='HOLD':x.state==='HOLD').reverse()
 const row=(key:string,g:Summary)=>{
  const v=unique?g.distinct:g
  return <tr key={key}><td>{labels[key]??key}</td><td>{g.total}</td><td>{v.entered}</td><td>{v.closed}</td><td>{v.wins} / {v.losses}</td><td>{cash(v.closed?v.positive:null)}</td><td>{cash(v.closed?v.negative:null)}</td><td>{cash(v.mean)}</td></tr>
 }
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">69 · {tr('วิเคราะห์เท่านั้น','Research only')}</span>
 <a className="h-up" href={routes[70]}>{tr('ทดสอบจุดเข้าและออก','Entry and exit tests')} ↗</a>
 <a className="h-up" href={routes[68]}>{tr('กลับหน้าผู้ช่วย','Decision desk')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('ทำไมแผนยังไม่ได้เข้า','Why plans were skipped')}</h1>
 <p>{tr('ข้อมูล ณ','Snapshot')} {time(r.at)} · {tr('ไม่มีการส่งคำสั่ง','No orders')}</p></div></div>
 <section className="panel panel-pad">
 <h2>{tr('ผลติดตามสดจากสมุดบันทึก','Recorded forward observations')}</h2>
 <div className="hz-grid my-4">{[[tr('บันทึกทั้งหมด','Recorded'),r.total],[tr('ผ่านด่านแรก','Initially eligible'),r.total-(s.HOLD??0)],[tr('เคยเข้าติดตาม','Ever entered'),r.entered],[tr('ปิดพร้อมผล','Closed'),s.CLOSED??0]].map(([k,v])=>
 <div key={k} className="rounded border border-slate-700 p-4"><p className="hint">{k}</p><strong className="text-2xl">{v}</strong></div>)}</div>
 <div className="flex flex-wrap gap-4">{Object.entries(s).map(([k,v])=><span key={k}>{labels[k]??k} {v}</span>)}</div>
 <p className="hint">{tr('ขาดช่วงจากการเริ่มบริการใหม่','Interrupted by restart')} {r.causes.restart??0} · {tr('ราคาขาดช่วง','Quote gaps')} {r.causes.gap??0} · {tr('พัก','Paused')} {r.causes.pause??0}</p>
 <p className="mt-3">{tr('ในแผนรอก่อน ผลตอบแทนสุทธิที่ TP2 ต่ำกว่า 1.25 เท่าของความเสี่ยง','Hold plans with net TP2 reward below 1.25× risk')} <b className="gold">{r.lowRR} / {r.held.total}</b> · {tr('สเปรดเกิน 5 bp','Spread above 5 bp')} {r.wide}</p>
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('จำลองย้อนหลังหากข้ามด่านยืนยัน','Historical replay without confirmation')}</h2>
 <p>{tr('เริ่มจากแท่งนาทีถัดไป ใช้ราคาเปิดที่เข้าโซนก่อนหมดอายุ จำลองทุกแผนแยกกัน ไม่มีข้อมูลคิวซื้อขายย้อนหลัง','Start next minute at a qualifying open before expiry. Plans are replayed separately without historical order queues.')}</p>
 <div className="meta-nav my-4 flex-wrap">
 <button aria-pressed={unique} onClick={()=>toggle(true)}>{labels.kept}</button>
 <button aria-pressed={!unique} onClick={()=>toggle(false)}>{tr('นับทุกสัญญาณ','All signals')}</button></div>
 <p>{tr('แผนรอก่อนที่จำลองเข้า','Hold entries')} {m.entered} · {tr('ปิด','Closed')} {m.closed} · {tr('สุทธิเฉลี่ยต่อแผนที่ปิด','Mean net per close')} {cash(m.mean)} USDT</p>
 <p className="hint">{tr('จากแผนรอก่อนทั้งหมด รอข้อมูล','Across all hold plans, pending')} {r.held.pending} · {tr('ข้อมูลขาด','Missing data')} {r.held.gaps}</p>
 <div className="meta-nav my-3 flex-wrap">
 <button aria-pressed={only} onClick={()=>limit(true)}>{tr('ติดเงื่อนไขเดียว','Only blocker')}</button>
 <button aria-pressed={!only} onClick={()=>limit(false)}>{tr('รวมแผนที่ติดหลายข้อ','Include overlapping blockers')}</button></div>
 <div className="table-scroll"><table>{head([tr('กลุ่ม','Group'),tr('แผน','Plans'),tr('เข้า','Entered'),tr('ปิด','Closed'),tr('ชนะ / แพ้','Wins / losses'),tr('รวมกำไร','Gains'),tr('รวมขาดทุน','Losses'),tr('เฉลี่ย USDT','Mean USDT')])}
 <tbody>{row('held',r.held)}{Object.entries(r.groups).map(([k,g])=>row(k,only?g.only:g.all))}</tbody></table></div>
 <p className="hint">{tr('แถวแรกครอบคลุมทุกแผนรอก่อน โหมดไม่ซ้อนเลือกสถานะแรกต่อเหรียญจนปิดภายในแต่ละแถว ห้ามบวกข้ามแถวหรือใช้เป็นผลพอร์ต','First row includes all holds. Each row independently keeps the first entry per asset until exit in non-overlap mode. Do not sum rows or interpret as portfolio P&L.')}</p>
 <p className="hint">{tr('หักค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อขา หากแตะทั้งสองด้านในแท่งเดียวคิดจุดหยุดก่อน ปรับจุดหยุดตามราคาตั้งแต่แท่งถัดไป ผลจำลองไม่ยืนยันว่าซื้อขายได้จริง','Fees 0.10% and slippage 0.05% per side. Stop before TP3 within ambiguous bars. Trail from next bar. Simulated fills are uncertain.')}</p>
 </section>
 <section className="panel panel-pad mt-4"><h2>{tr('ตรวจทีละแผน','Inspect individual plans')}</h2>
 <div className="meta-nav my-3 flex-wrap">{['held','kept','other'].map(k=><button key={k} aria-pressed={filter===k} onClick={()=>choose(k)}>{labels[k]}</button>)}</div>
 <div className="table-scroll max-h-96"><table>{head(['#',tr('เหรียญ','Asset'),tr('บันทึก','Recorded'),tr('สถานะสด','Recorded state'),tr('เหตุที่รอ','Blocks'),'TP2 / R',tr('ย้อนหลัง','Replay'),tr('เวลาเข้า','Entry time'),tr('เข้าจำลอง','Buy'),tr('ออกจำลอง','Sell'),tr('สุทธิ USDT','Net USDT')])}
 <tbody>{lines.map(x=><tr key={x.id}><td>{x.id}</td><td>{x.symbol}</td><td>{time(x.created)}</td><td>{labels[x.state]??x.state}</td><td>{x.blocks.map(k=>labels[k]??k).join(' · ')||'—'}</td><td>{f(x.rr,2)}</td><td>{labels[x.outcome]}</td><td>{x.entered?time(x.entered):'—'}</td><td>{x.buy?f(x.buy,2):'—'}</td><td>{x.sell?f(x.sell,2):'—'}</td><td>{cash(x.pnl)}</td></tr>)}</tbody></table></div></section>
 </main>
}
