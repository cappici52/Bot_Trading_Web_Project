import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Stats={trades:number;days:number;longest:number;win:number|null;costs:number;gross:number;net:number;stress:number;dd:number}
type Panel={n:number;total:number;stats:Record<string,Stats>;intervals:Record<string,number[]>}
type Report={early:Panel;late:Panel}

export default function Phase47(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,select]=useState<keyof Report>('late')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase47',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x:number|null,p=2)=>x==null?'—':f(x*100,p)+'%'
 const value=(x:number)=><span className={x<0?'text-red-400':x>0?'h-up':''}>{pct(x)}</span>
 const labels:Record<string,string>={daily:tr('ขายทุกวันตาม Phase 46','Phase 46 daily exits'),merge:tr('ถือต่อเมื่อสัญญาณซื้อติดกัน','Consecutive signals'),trend:tr('ถือจนหมดขาขึ้น','Hold through uptrend'),passive:tr('ซื้อแล้วถือ','Buy and hold'),cash:tr('เงินสด','Cash')}
 const periods={early:'01 Jul 2022 – 30 Jun 2024',late:'01 Jul 2024 – 31 Jul 2025'}
 const r=report?.[period]
 const s=r?.stats
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">BTC / USDT · 47</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('ถือนานขึ้นช่วยลดต้นทุนได้แค่ไหน','How much does holding longer save?')}</h1>
 <p>{tr('ข้อมูลย้อนหลังชุดเดิม · แยกจากการทดลอง 180 วัน · ไม่มีคำสั่งซื้อขาย','Reused history · Separate from the 180-day study · No orders')}</p></div></div>
 <div className="flex flex-wrap mb-4 gap-2">{(['early','late'] as const).map(k=><button key={k} aria-pressed={period===k} className={period===k?'!text-emerald-300 !border-emerald-400':''} onClick={()=>select(k)}>{periods[k]}</button>)}</div>
 {!r||!s?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{tr('ผลตอบแทนสุทธิสะสม','Compounded net return')}</h2>
 <p>{tr('วันที่เปรียบเทียบได้','Matched days')} {r.n} / {r.total} · {tr('วันข้อมูลขาด','Missing days')} {r.total-r.n}</p>
 <div className="grid gap-3 my-4 sm:grid-cols-2 lg:grid-cols-4">
 {['daily','merge','trend','passive'].map(k=><div key={k} className="p-4 rounded-lg border border-slate-700">
 <div>{labels[k]}</div><strong className="block text-2xl my-2">{value(s[k].net)}</strong>
 <div>{s[k].trades} {tr('เทรด','trades')} · {s[k].days} {tr('วันที่ถือ','days invested')}</div>
 </div>)}</div>
 <p>{tr('เมื่อถือในวันเดิมทุกวันแต่ไม่ขายแล้วซื้อซ้ำ จำนวนเทรดลดลง','Keeping identical exposure dates and avoiding re-entry removes')} <strong>{s.daily.trades-s.merge.trades}</strong> {tr('ครั้ง ผลสุทธิเปลี่ยนไป','trades. Net return changes by')} <strong>{f(100*(s.merge.net-s.daily.net),2)}</strong> {tr('จุดเปอร์เซ็นต์','percentage points')}</p>
 <p className="hint">{tr('การถือจนหมดขาขึ้นเปลี่ยนวันที่ถือด้วย ผลต่างจึงรวมทั้งต้นทุนและการเปลี่ยนแปลงราคา','Holding through an uptrend changes exposure dates too. Both costs and price moves affect the difference.')}</p>
 </section>
 <section className="panel panel-pad"><h2>{tr('ต้นทุนและความเสี่ยง','Costs and risk')}</h2>
 <div className="table-scroll"><table>{head([tr('วิธี','Method'),tr('ชนะ','Wins'),tr('เฉลี่ยวัน/เทรด','Days/trade'),tr('นานสุด (วัน)','Longest (days)'),tr('ก่อนต้นทุน','Gross'),tr('ต้นทุน USDT','Costs USDT'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5 สุทธิ','Net at 1.5×'),tr('ลดลงสูงสุด','Max drawdown')])}
 <tbody>{Object.entries(s).map(([k,v])=><tr key={k}><td>{labels[k]}</td><td>{pct(v.win)}</td><td>{v.trades?f(v.days/v.trades,1):'—'}</td><td>{v.longest}</td><td>{value(v.gross)}</td><td>{f(v.costs*10000,2)}</td><td>{value(v.net)}</td><td>{value(v.stress)}</td><td>{pct(v.dd)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ทุนจำลอง 10,000 USDT ต้นทุนขาละ 0.15% และทดสอบซ้ำที่ 0.225% คิดเฉพาะตอนเข้าและออก ยอดต้นทุนเป็นผลรวมที่จ่ายจากทุนที่เปลี่ยนตามเวลา','10,000 USDT simulated capital. Costs of 0.15% or 0.225% per side at entry and exit only. Total costs reflect changing account size.')}</p>
 </section>
 <section className="panel panel-pad"><h2>{tr('ถือจนหมดขาขึ้นดีกว่าวิธีอื่นแค่ไหน','Holding through the uptrend vs alternatives')}</h2>
 <p>{tr('ช่วงความเชื่อมั่น 95% ของผลต่างเฉลี่ยรายวัน · สุ่มเป็นกลุ่ม 7 วัน 5,000 ครั้ง','95% interval for the mean daily difference · 5,000 seven-day block resamples')}</p>
 <div className="table-scroll"><table>{head([tr('เทียบกับ','Compared with'),tr('ขอบล่าง','Lower'),tr('ขอบบน','Upper'),tr('ผลย้อนหลัง','Historical evidence')])}
 <tbody>{Object.entries(r.intervals).map(([k,[lo,hi]])=><tr key={k}><td>{labels[k]}</td><td>{pct(lo,3)}</td><td>{pct(hi,3)}</td><td>{lo>0?tr('สูงกว่า','Higher'):hi<0?tr('ต่ำกว่า','Lower'):tr('ยังไม่ชัดเจน','Inconclusive')}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ใช้สัญญาณเข้ากฎผสม Phase 46 เวลา 19:00 น. ไทย ตัดสินใจรายวัน ขายเมื่อผลตอบแทน 7 วันไม่เป็นบวก ปิดทุกสถานะเมื่อจบช่วงข้อมูลต่อเนื่อง เริ่มใหม่เมื่อข้อมูลครบ ผลย้อนหลังยังยืนยันอนาคตไม่ได้','Use Phase 46 combined entries at 12:00 UTC. Check daily and exit when the seven-day return is no longer positive. Close at each segment end and restart after gaps. Historical results cannot establish future performance.')}</p>
 </section></>}
 </main>
}
