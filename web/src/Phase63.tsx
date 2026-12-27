import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Stats={n:number;dates:number;wins:number;mean:number|null;stress:number|null;reasons:{target:number;stop:number;timeout:number}}
type Rules=Record<string,Stats>
type Panel={all:Rules;states:Record<string,Rules>;assets:Record<string,Rules>}
type Report={selected:string;dev:Panel;test:Panel;evidence:{cash:number|null;edge:number|null;halves:(number|null)[];failed:string[]}}

export default function Phase63(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [r,set]=useState<Report|null>()
 const [key,choose]=useState<'dev'|'test'>('test')
 const [detail,inspect]=useState('')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/exits63.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(data=>{if(!c.signal.aborted)set(data)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const names:Record<string,string>={mean1:'1 ATR · SMA20',two1:'1 ATR · 2R',mean15:'1.5 ATR · SMA20',two15:'1.5 ATR · 2R'}
 const states:Record<string,string>={up:tr('BTC ขาขึ้น','BTC up'),flat:tr('BTC แกว่งตัว','BTC sideways'),down:tr('BTC ขาลง','BTC down')}
 const failures:Record<string,string>={count:tr('อย่างน้อย 50 รายการ','At least 50 trades'),dates:tr('อย่างน้อย 20 วันเข้า','At least 20 entry days'),halves:tr('บวกทั้งสองครึ่ง','Positive in both halves'),cash:tr('ขอบล่างเทียบเงินสดเป็นบวก','Positive lower bound vs cash'),edge:tr('ขอบล่างเทียบกฎเดิมเป็นบวก','Positive lower bound vs original')}
 const value=(x:number|null)=>x==null?'—':<span className={x<0?'text-red-400':'h-up'}>{f(100*x,3)}%</span>
 const rule=detail||r?.selected||''
 const panel=r?.[key]
 const table=(rows:Rules,label:(s:string)=>string)=><div className="table-scroll"><table>
 <thead><tr>{[tr('กลุ่ม','Group'),tr('ครั้ง','Trades'),tr('วันเข้า','Entry days'),tr('ชนะ','Win rate'),tr('สุทธิเฉลี่ย','Mean net'),tr('ต้นทุน ×1.5','Costs ×1.5'),'TP','SL',tr('ครบ 8 ชม.','8h timeout')].map(x=><th key={x}>{x}</th>)}</tr></thead>
 <tbody>{Object.entries(rows).map(([k,x])=><tr key={k}><td>{label(k)}</td><td>{x.n}</td><td>{x.dates}</td><td>{x.n?f(x.wins/x.n*100,1)+'%':'—'}</td><td>{value(x.mean)}</td><td>{value(x.stress)}</td><td>{x.reasons.target}</td><td>{x.reasons.stop}</td><td>{x.reasons.timeout}</td></tr>)}</tbody>
 </table></div>
 const slice=(groups:Record<string,Rules>)=>Object.fromEntries(Object.entries(groups).map(([k,g])=>[k,g[rule]]))
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">4H BUY · 63</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('เทียบจุดขายเมื่อราคากลับสู่ค่าเฉลี่ย','Mean reversion exit comparison')}</h1>
 <p>{tr('ย้อนหลัง Binance Spot · 12 เหรียญ · สัญญาณซื้อ 4 ชั่วโมง · ไม่มีคำสั่งซื้อขาย','Binance Spot replay · 12 assets · Four-hour BUY signals · No orders')}</p></div></div>
 {!r||!panel?<p>{r===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{tr('ผลตรวจซ้ำของวิธีที่เลือกจากชุดแรก','Validation of the development pick')} · {names[r.selected]}</h2>
 <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 my-3">
 {[[tr('สุทธิเฉลี่ย','Mean net'),r.test.all[r.selected].mean],[tr('ต้นทุนเพิ่ม 50%','Costs +50%'),r.test.all[r.selected].stress],[tr('ขอบล่างเทียบเงินสด','Lower vs cash'),r.evidence.cash],[tr('ขอบล่างเทียบกฎเดิม','Lower vs original'),r.evidence.edge]].map(([name,x])=><div className="p-3 rounded-lg border border-slate-700" key={name}><small>{name}</small><strong className="block text-xl">{value(x as number|null)}</strong></div>)}</div>
 <p className="gold">{r.evidence.failed.length?tr('ยังไม่ผ่าน','Unmet criteria')+' · '+r.evidence.failed.map(x=>failures[x]).join(' · '):tr('ผ่านเกณฑ์วิจัย','Research gates passed')}</p>
 <p className="hint">{tr('เลือกจากค่าเฉลี่ยเมื่อต้นทุนสูงในชุดแรกเท่านั้น ขอบล่างใช้ต้นทุนสูง สุ่มซ้ำเป็นช่วง 7 วัน 10,000 รอบ ปรับสำหรับสองการเปรียบเทียบ','Selected by stressed development mean only. Stressed lower bounds use 10,000 seven-day block resamples adjusted for two comparisons.')}</p></section>
 <section className="panel panel-pad mt-4">
 <div className="meta-nav mb-4">{(['dev','test'] as const).map(k=><button key={k} aria-pressed={key===k} onClick={()=>choose(k)}>{k==='dev'?tr('คัดเลือก · ส.ค. 2023–ก.ค. 2024','Develop · Aug 2023–Jul 2024'):tr('ตรวจซ้ำ · ส.ค. 2024–มี.ค. 2025','Validate · Aug 2024–Mar 2025')}</button>)}</div>
 {table(panel.all,k=>names[k]+(k===r.selected?tr(' · เลือกไว้',' · Pick'):k==='mean1'?tr(' · เดิม',' · Original'):''))}
 <p>{tr('เข้าเมื่อปิดต่ำกว่า SMA20 ลบ 2 ส่วนเบี่ยงเบนมาตรฐาน ทุกรูปแบบใช้จุดเข้าเดียวกัน ออกที่ค่าเฉลี่ยเดิมหรือกำไรสองเท่าของระยะหยุด คิดต้นทุน 0.15% หรือ 0.225% ต่อขา','Close below SMA20 minus two standard deviations. Identical entries, exits at the frozen mean or twice the stop distance. Costs per side 0.15% or 0.225%.')}</p></section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('ดูแยกตามตลาดและเหรียญ','Explore by market and asset')}</h2>
 <div className="meta-nav mb-3">{Object.entries(names).map(([k,n])=><button key={k} aria-pressed={rule===k} onClick={()=>inspect(k)}>{n}</button>)}</div>
 {table(slice(panel.states),k=>states[k])}
 <p className="hint">{tr('แบ่งตามผลตอบแทน BTC 7 วันก่อนเข้า ขาขึ้นเกิน +5% ขาลงต่ำกว่า −5% ที่เหลือแกว่งตัว','BTC return over the prior seven days. Above +5% is up, below −5% is down, otherwise sideways.')}</p>
 {table(slice(panel.assets),k=>k)}
 <p className="gold">{tr('ตัวอย่างอาจซ้อนกัน ค่าเฉลี่ยต่อครั้งไม่ใช่กำไรสะสม เปลี่ยนทั้งเหรียญและเวลา ผลกลุ่มย่อยใช้สำรวจเท่านั้น','Examples may overlap. Means per trade are not portfolio returns. Dates and assets both change. Subgroups are exploratory.')}</p>
 </section></>}</main>
}
