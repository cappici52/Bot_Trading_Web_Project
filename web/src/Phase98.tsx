import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Position={qty:number;amount:number;at:number;rule:string;entry:number;until:number|null;stop:number|null;plan?:{targets:number[]}}
type Account={cash:number;fees:number;slip:number;buys:number;sells:number;realized:number;positions:Record<string,Position>;equity:number|null;net:number|null}
type Plan={entry:number;stop:number;targets:number[];zone:number[];expires:number}
type Event={id:number;book:string;symbol:string;action:string;at:number;reason:string;detail:{price?:number;qty?:number;fee?:number;pnl?:number;state?:string;stop?:number;plan?:Plan;quote?:Quote}}
type Quote={ask:number;bid:number;valid:number;event:number}
type Report={start:number|null;last:number|null;paused:boolean;error:boolean;at:number;feed:string;gaps:number;waiting:boolean;
 books:Record<string,Account>;quotes:Record<string,Quote>;journal:Event[];more:boolean;pending:Record<string,{side:string;rule:string}>;plans:Record<string,Plan>}
const assets=['BTCUSDT','ETHUSDT','SOLUSDT']
const asset=(s:string)=>s.replace('USDT','')

export default function Phase98(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report>(),[error,fail]=useState(false),[offset,page]=useState(0)
 const [refresh,reload]=useState(0),[busy,lock]=useState(false)
 useEffect(()=>{
  const c=new AbortController()
  let timer=0,stale=0
  async function load(){
   const start=Date.now(),clock=performance.now()
   try{
    const res=await fetch('/api/race98?offset='+offset,{cache:'no-store',signal:AbortSignal.any([c.signal,AbortSignal.timeout(6000)])})
    if(!res.ok)throw Error()
    const x:Report=await res.json()
    if(c.signal.aborted)return
    clearTimeout(stale)
    function publish(){
     const now=x.at+Math.max(Date.now()-start,performance.now()-clock)
     const quotes=Object.fromEntries(Object.entries(x.quotes).filter(([,v])=>v.valid>now))
     const plans=Object.fromEntries(Object.entries(x.plans).filter(([s,p])=>quotes[s]&&p.expires>now))
     set({...x,quotes,plans})
     const next=Math.min(...Object.values(quotes).map(q=>q.valid),...Object.values(plans).map(p=>p.expires))
     if(Number.isFinite(next))stale=window.setTimeout(publish,Math.ceil(next-now))
    }
    publish();fail(false)
   }catch{if(!c.signal.aborted){clearTimeout(stale);set(undefined);fail(true)}}
   if(!c.signal.aborted)timer=window.setTimeout(load,1500)
  }
  void load()
  return ()=>{c.abort();clearTimeout(timer);clearTimeout(stale)}
 },[offset,refresh])
 async function pause(){
  if(!data||busy)return
  if(!confirm(data.paused?tr('กลับมาติดตามด้วยราคาสดถัดไปหรือไม่','Resume with the next live quotes?'):tr('พักทุกพอร์ต รวมถึงการตัดขาดทุน ยกเลิกการซื้อที่รออยู่และคงสถานะเดิมหรือไม่','Freeze all books including stops, cancel pending buys and retain positions?')))return
  lock(true)
  try{
   const r=await fetch('/api/race98/pause?paused='+!data.paused,{method:'POST',headers:{'X-Lab':'98'},signal:AbortSignal.timeout(5000)})
   if(!r.ok)throw Error()
   reload(x=>x+1)
  }catch{alert(tr('เปลี่ยนสถานะไม่สำเร็จ กรุณาตรวจอีกครั้ง','Could not verify the change. Check status.'))}
  finally{lock(false)}
 }
 const names:Record<string,string>={A:tr('75 · ครบทุกกรอบ','75 · All frames'),B:tr('96 · สลับตามตลาด','96 · Regime routing'),
 C:tr('ถือ BTC','BTC hold'),D:tr('ถือสามเหรียญเท่ากันตอนเริ่ม','Equal initial basket')}
 const labels:Record<string,string>={start:tr('เริ่มพร้อมกัน','Common start'),restart:tr('เปิดบริการ','Service start'),
 hold:tr('ซื้อแล้วถือ','Buy and hold'),pullback:tr('รอราคาย่อพร้อมปริมาณ','Waiting for volume pullback'),
 original:tr('ตลาดไม่ผ่าน','Market excluded'),macro:tr('สัปดาห์และวันอ่อนแรง','Weak week and day'),
 full:tr('แท่ง 15 นาทีไม่ยืนยัน','15m unconfirmed'),cooldown:tr('รอรอบ 7 วัน','Seven-day slot active'),
 overlap:tr('มีสถานะอยู่','Already held'),regime:tr('รอสภาพตลาด','Waiting for regime'),gap:tr('ข้อมูลขาดช่วง','Feed gap'),
 filter:tr('ไม่ผ่านตัวกรอง','Filtered'),confirm:tr('รอยืนยันในโซน','Awaiting zone confirmation'),invalid:tr('แผนใช้ไม่ได้','Invalidated'),
 zone:tr('ออกนอกโซน','Outside zone'),cash:tr('เงินไม่พอ','Insufficient funds'),history:tr('แท่งปิดไม่ครบ','Incomplete candles'),
 expired:tr('หมดเวลา','Expired'),stop:tr('หยุดขาดทุน','Stop'),timeout:tr('ครบกำหนด','Time exit'),
 pause:tr('พัก','Paused'),resume:tr('ทำงานต่อ','Resumed'),unavailable:tr('ไม่พร้อม','Unavailable'),
 '75-full':names.A,'73-stop5':tr('73 · สวิง SL 5%','73 · Swing 5% stop'),'89-stronger':tr('89 · แข็งแรงกว่า BTC','89 · Stronger than BTC'),
 strong:tr('ขึ้นแรง','Strong'),up:tr('ขึ้น','Up'),range:tr('ในกรอบ','Range'),down:tr('ลง','Down'),volatile:tr('ผันผวน','Volatile')}
 const fmt=(n?:number|null,d=2)=>n==null?'—':f(n,d)
 const signed=(n?:number|null)=><span className={n==null?'':n>0?'h-up':n<0?'h-down':''}>{n!=null&&n>0?'+':''}{fmt(n)}</span>
 const heads=(a:string[])=><thead><tr>{a.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const header=<header className="desk-row flex-wrap"><strong>PAPER DESK</strong><span className="tag">98 · {tr('จำลองเท่านั้น','Paper only')}</span>
  <a href={routes[97]}>{tr('ทดสอบย้อนหลัง','Historical tests')} ↗</a>
  <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 if(!data)return <main className="workspace hz meta mx-auto">{header}<p className="my-6">{error?tr('บริการไม่พร้อม กำลังเชื่อมต่อใหม่','Service unavailable. Retrying…'):'…'}</p></main>
 const count=Object.keys(data.quotes).length
 const status=data.paused?tr('พักทุกพอร์ต','All paused'):data.error?tr('ประมวลผลขัดข้อง','Worker error'):count<3?tr('ข้อมูลสดไม่ครบ','Incomplete feed'):!data.start?tr('รอราคาถัดไปและปริมาณที่พอ','Waiting for price and size'):tr('กำลังแข่งขัน','Running')
 const valid=(b:Account)=>Object.keys(b.positions).every(s=>!!data.quotes[s])
 const list=Object.entries(data.books)
 const ranked=data.start&&count===3&&!data.error&&list.every(([,b])=>b.net!=null)
 if(ranked)list.sort(([,a],[,b])=>b.net!-a.net!)
 return <main className="workspace hz meta mx-auto">
  {header}
  <div className="workspace-header flex-wrap gap-3">
   <div><h1>{tr('แข่งขัน 4 พอร์ตจำลอง','Four paper portfolios')}</h1>
    <p className="hint">10,000 USDT / {tr('พอร์ต','book')} · {tr('เริ่ม','Started')} {data.start?time(data.start):'—'} · {tr('ขาดช่วง','Gaps')} {data.gaps}</p></div>
   <button className={data.paused?'h-up':'h-down'} disabled={busy} onClick={pause}>{data.paused?tr('เริ่มต่อ','Resume'):tr('พักฉุกเฉินทุกพอร์ต','Pause all books')}</button>
  </div>
  <section className="panel panel-pad">
   <div className="flex flex-wrap justify-between gap-2"><strong className={ranked&&!data.paused?'h-up':'gold'}>{status} · Binance Spot {count}/3</strong><span className="hint">{data.feed} · {time(data.at)}</span></div>
   <div className="grid gap-3 mt-3 sm:grid-cols-3">{assets.map(s=>{
    const q=data.quotes[s]
    return <div className="rounded bg-black/20 p-3" key={s}><strong>{asset(s)} / USDT</strong>
     <p>{q?'Bid '+f(q.bid)+' · Ask '+f(q.ask):labels.unavailable}</p>
     <p className="hint">{q&&time(q.event)}</p></div>
   })}</div>
  </section>
  <div className="grid gap-3 my-4 md:grid-cols-2">{list.map(([k,b])=>{
   const ok=valid(b)
   return <section className="panel panel-pad" key={k}>
    <div className="flex justify-between gap-2"><h2>{k} · {names[k]}</h2>
     <span className="gold">{ranked?'#'+(1+list.filter(([,v])=>v.net!>b.net!).length):'—'}</span></div>
    <div className="flex flex-wrap items-end gap-3 my-3"><strong className="text-xl">{ok?fmt(b.equity):'—'} USDT</strong>
     <span>{signed(ok?b.net:null)} {ok&&b.net!=null?'('+f(b.net/100,3)+'%)':''}</span></div>
    <div className="grid grid-cols-3 gap-2 mb-3">
     {[[tr('เงินสด','Cash'),f(b.cash)],[tr('ปิดแล้วสุทธิ','Realized'),f(b.realized)],[tr('ซื้อ / ขาย','Buys / sells'),b.buys+' / '+b.sells],
       [tr('ค่าธรรมเนียม','Fees'),f(b.fees)],[tr('ราคาคลาดเคลื่อน','Slippage'),f(b.slip)],[tr('ถืออยู่','Positions'),Object.keys(b.positions).length]].map(([n,v])=>
       <div key={n}><p className="hint">{n}</p>{v}</div>)}
    </div>
    {!Object.keys(b.positions).length&&<p className="hint">{tr('ถือเงินสด ยังไม่เปิดสถานะ','Cash only, no open position')}</p>}
    {Object.entries(b.positions).map(([s,p])=><div className="border-t border-slate-700 py-2" key={s}>
     <div className="flex justify-between"><strong>{f(p.qty,8)} {asset(s)}</strong>{signed(data.quotes[s]?p.qty*data.quotes[s].bid-p.amount:null)}</div>
     <p className="hint">{labels[p.rule]} · {time(p.at)} · {tr('เข้า','Entry')} {f(p.entry)} · SL {fmt(p.stop)}</p>
     {p.plan&&<p>{p.plan.targets.map((v,i)=>'TP'+(i+1)+' '+f(v)).join(' · ')}</p>}
     {p.until&&<p className="hint">{tr('ครบกำหนด','Time exit')} {time(p.until)}</p>}</div>)}
    {k==='B'&&Object.entries(data.plans).map(([s,p])=>data.quotes[s]&&p.expires>data.at&&<p className="gold" key={s}>{asset(s)} · {labels.confirm} {p.zone.map(v=>f(v)).join(' – ')}</p>)}
    {Object.entries(data.pending).filter(([id])=>id.startsWith(k)).map(([id,o])=><p className="gold" key={id}>{o.side} · {asset(id.slice(1))} · {labels[o.rule]} · {tr('รอราคา','Awaiting quote')}</p>)}
   </section>
  })}</div>
  <p className="hint">{tr('มูลค่าถือครองใช้ Bid สด ยังไม่หักค่าขาย ซื้อที่ Ask ขายที่ Bid คิดค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อขา หน่วงอย่างน้อย 250 มิลลิวินาที','Marked at fresh bid before exit costs. Buy at ask, sell at bid. Per side 0.10% fee, 0.05% slippage and at least 250 ms latency.')}</p>
  <section className="panel panel-pad mt-4">
   <div className="flex justify-between flex-wrap gap-3"><h2>{tr('บันทึกการตัดสินใจ','Decision journal')}</h2>
    <div className="meta-nav"><button disabled={!offset} onClick={()=>page(Math.max(0,offset-30))}>←</button>
     <span>{1+offset/30}</span><button disabled={!data.more} onClick={()=>page(offset+30)}>→</button></div></div>
   <div className="table-scroll"><table>{heads([tr('เวลา','Time'),tr('พอร์ต','Book'),tr('เหรียญ','Asset'),tr('เหตุการณ์','Action'),tr('เหตุผล','Reason'),tr('ราคา','Price'),tr('จำนวน','Qty'),tr('ค่าธรรมเนียม','Fee'),tr('กำไรสุทธิ','Net P&L')])}
    <tbody>{data.journal.map(x=><tr key={x.id}><td>{time(x.at)}</td><td>{x.book}</td><td>{asset(x.symbol)}</td><td>{x.action}</td>
     <td><details><summary>{labels[x.reason]??x.reason} {x.detail.state&&labels[x.detail.state]}</summary>
      <pre className="text-xs whitespace-pre-wrap max-w-sm">{JSON.stringify(x.detail,null,2)}</pre></details></td>
     <td>{fmt(x.detail.price)}</td><td>{fmt(x.detail.qty,8)}</td><td>{fmt(x.detail.fee,4)}</td><td>{signed(x.detail.pnl)}</td></tr>)}</tbody>
   </table></div>
  </section>
 </main>
}
