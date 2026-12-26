import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Row={key:string;net:number;stress:number;dd:number;cost:number;turnover:number}
type Week={at:number;cut:number;state:string;weights:Record<string,number>;pnl:number;
 relative:number;trend:number;vol:number;corr:number;breadth:number}
type Panel={key:string;start:number;end:number;names:string[];rows:Row[];passed:boolean;bounds:number[];
 regimes:{key:string;n:number;pnl:number|null}[];history:Week[]}
const date=(t:number)=>new Date(t).toISOString().slice(0,10)
const coin=(s:string)=>s.slice(0,-4)
const colors:Record<string,string>={bitcoin:'#fbbf24',alts:'#5eead4',down:'#f87171',range:'#94a3b8',volatile:'#c4b5fd'}

export default function Regimes43(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<{panels:Panel[]}|null>(),[index,pick]=useState(1),[filter,show]=useState('')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/regimes43',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(x=>{if(!c.signal.aborted)set(x)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const names:Record<string,string>={
  assets:tr('เหรียญใหม่ · ช่วงก่อน','New assets · earlier'),time:tr('เหรียญเดิม · ช่วงหลัง','Familiar assets · later'),
  both:tr('เหรียญใหม่ · ช่วงหลัง','New assets · later'),router:tr('ปรับตามตลาด','Regime allocation'),
  btc:tr('ถือ BTC','Hold BTC'),basket:tr('ถือครบ 11 เหรียญ','Hold all 11'),cash:tr('เงินสด USDT','USDT cash'),
  trend:'BTC · SMA 200',bitcoin:tr('BTC นำ','BTC leads'),alts:tr('Altcoin นำ','Altcoins lead'),
  down:tr('ขาลง','Downtrend'),range:tr('ออกข้าง','Sideways'),volatile:tr('ผันผวนสูง','Volatile')}
 const pct=(v:number)=>f(v*100,2)+'%'
 const val=(v:number|null,percent=false)=>v==null?'—':<span className={v<0?'text-red-400':v>0?'h-up':''}>{percent?pct(v):f(v,2)}</span>
 const btn=(on:boolean)=>'border rounded-md px-3 py-2 '+(on?'h-up bg-teal-950':'border-slate-700')
 const head=(a:string[])=><thead><tr>{a.map(s=><th key={s}>{s}</th>)}</tr></thead>
 const p=data?.panels[index]
 const weights=(w:Week)=>Object.keys(w.weights).length===3?Object.keys(w.weights).map(coin).join(' · '):w.weights.BTCUSDT?'BTC '+pct(w.weights.BTCUSDT):'USDT'
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">RESEARCH · 43</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('BTC, Altcoin หรือเงินสด','BTC, altcoins or cash')}</h1>
 <p>{tr('ทดสอบย้อนหลัง · 10,000 USDT ต่อพอร์ต · ไม่มีคำสั่งซื้อขาย','Historical study · 10,000 USDT per portfolio · No orders')}</p></div>
 <span className="hint">BTC Dominance · {tr('ไม่มีข้อมูลที่ยืนยันสิทธิ์แล้ว','Authorized data unavailable')}</span></div>
 {!data||!p?<p>{data===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <div className="desk-row flex-wrap">{data.panels.map((v,i)=><button key={v.key} aria-pressed={i===index} className={btn(i===index)} onClick={()=>{pick(i);show('')}}>{names[v.key]}</button>)}
 <strong className="ms-auto gold">{p.passed?tr('ผ่านเกณฑ์ชุดนี้','Panel passed'):tr('ยังไม่ผ่านเกณฑ์','Below criteria')}</strong></div>
 <h2 className="py-3">{date(p.start)} → {date(p.end)} UTC</h2>
 <p className="hint">{p.names.map(coin).join(' · ')}</p>
 <div className="table-scroll"><table>{head([tr('พอร์ต','Portfolio'),tr('สุทธิ','Return'),tr('ลดลงสูงสุด','Max DD'),tr('ต้นทุน USDT','Costs USDT'),tr('ยอดซื้อขาย / ทุน','Turnover / capital'),tr('สุทธิเมื่อต้นทุน +50%','Return at +50% costs')])}
 <tbody>{p.rows.map(r=><tr key={r.key}><td>{names[r.key]}</td><td>{val(r.net,true)}</td><td>{pct(r.dd)}</td><td>{f(r.cost,2)}</td>
 <td>{f(r.turnover,2)}×</td><td>{val(r.stress,true)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ขอบล่างของผลสัมพัทธ์เทียบ BTC และตะกร้า','Relative lower bounds vs BTC and basket')} · {p.bounds.map(pct).join(' / ')}</p>
 </section>
 <section className="panel panel-pad">
 <h2>{tr('พอร์ตปรับตามตลาด · ผลแยกตามช่วง','Regime allocation · Contributions')}</h2>
 <p className="hint">{tr('แต่ละขีดแทนหนึ่งรอบ เรียงจากเก่าไปใหม่ เลือกสภาวะเพื่อกรองบันทึก','One segment per review, oldest first. Select a regime to filter the journal.')}</p>
 <div className="flex gap-px my-3">{p.history.map(w=><span key={w.at} className="flex-1 h-5" title={date(w.at)+' · '+names[w.state]}
 style={{background:colors[w.state],opacity:!filter||filter===w.state?1:.2}}/>)}</div>
 <div className="desk-row flex-wrap"><button className={btn(!filter)} onClick={()=>show('')}>{tr('ทั้งหมด','All')} ({p.history.length})</button>
 {p.regimes.map(r=><button key={r.key} className={btn(filter===r.key)} aria-pressed={filter===r.key} onClick={()=>show(r.key)}>
 <span style={{color:colors[r.key]}}>{names[r.key]} ({r.n})</span><br/>{val(r.pnl)} USDT</button>)}</div>
 <div className="table-scroll" style={{maxHeight:360}}><table>{head(['UTC',tr('สภาวะ','Regime'),tr('เป้าหมาย','Target'),tr('สุทธิ USDT','Net USDT'),'BTC / SMA − 1','ETH/BTC Δ30d',tr('ชนะ BTC','Breadth'),tr('ผันผวน','Volatility'),tr('สหสัมพันธ์','Correlation')])}
 <tbody>{[...p.history].reverse().filter(w=>!filter||w.state===filter).map(w=><tr key={w.at}><td>{date(w.at)}</td><td style={{color:colors[w.state]}}>{names[w.state]}</td>
 <td>{weights(w)}</td><td>{val(w.pnl)}</td><td>{pct(w.trend)}</td><td>{pct(w.relative)}</td><td>{pct(w.breadth)}</td><td>{pct(w.vol)}</td><td>{f(w.corr,2)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ทุกวันจันทร์ใช้ข้อมูลถึงปิดวันเสาร์ เงินที่เหลืออยู่ใน USDT หักต้นทุนเมื่อเปลี่ยนพอร์ตและขายปิดครั้งสุดท้าย','Monday reviews use Saturday closes. Unallocated funds stay in USDT. Results include switching and final liquidation costs.')}</p>
 </section>
 <section className="panel panel-pad"><h2>{tr('กฎตามลำดับการตัดสินใจ','Decision order')}</h2>
 <p>{tr('BTC ต่ำกว่า SMA 200 วันเกิน 3% ถือเงินสดทั้งหมด ถ้าผันผวนสูงถือ BTC 25% ถ้าราคาอยู่ในกรอบ ±3% ถือ BTC 50%','More than 3% below BTC SMA 200 means cash. High volatility targets 25% BTC. Within ±3% targets 50% BTC.')}</p>
 <p>{tr('ผันผวนสูงเมื่อส่วนเบี่ยงเบนมาตรฐานของผลตอบแทนรายวัน BTC ใน 30 วันถึง 4% หรือถึง 2.5% และสหสัมพันธ์เฉลี่ยทุกคู่ถึง 0.80','High volatility means 30-day standard deviation of daily BTC returns ≥4%, or ≥2.5% with mean pairwise correlation ≥0.80.')}</p>
 <p>{tr('ถ้าอย่างน้อย 6 จาก 10 เหรียญชนะ BTC ใน 30 วัน และ ETH/BTC เพิ่ม เลือกผู้ชนะที่ผลบวกและสภาพคล่องผ่าน 3 ตัวเท่ากัน ถ้าไม่ครบหรือไม่เข้าเงื่อนไขถือ BTC','When at least 6 of 10 beat BTC over 30 days and ETH/BTC rises, split among three eligible positive liquid leaders. Otherwise hold BTC.')}</p>
 <p className="hint">{tr('ต้นทุน 0.15% ต่อขา ต้องชนะทั้งสองเกณฑ์ที่ต้นทุนปกติและเพิ่ม ลดลงสูงสุดไม่เกิน 30% ขอบล่างทั้งคู่เป็นบวก ข้อมูลเคยใช้วิจัย ไม่รับประกันผลในอนาคต','Costs 0.15% per side. Require both benchmarks beaten under both costs, drawdown ≤30% and two positive lower bounds. Reused data. No guarantee of future returns.')}</p>
 </section></>}
 </main>
}
