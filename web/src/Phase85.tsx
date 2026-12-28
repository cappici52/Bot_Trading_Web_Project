import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Score={net:number;stress:number;dd:number;cost:number;spent:number;orders:number;stops:number;curve:number[]}
type Result={n:number;dates:number;better:number;difference:number;failed:string[];scores:Record<string,Score>;bounds:Record<string,number>}
type Panel={symbols:string[];results:Record<string,Result>}
type Report={panels:Record<string,Record<string,Panel>>}

export default function Phase85(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [group,choose]=useState('extension'),[period,select]=useState('first'),[method,pick]=useState('walk')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study85.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(data=>{if(!c.signal.aborted)set(data)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!report)return <main className="workspace">{report===null?tr('ยังไม่มีรายงาน โปรดรัน python -m server.phase85','Report unavailable. Run python -m server.phase85'):'…'}</main>
 const names:Record<string,string>={selected:tr('A · บอตเลือก','A · Selected'),basket:tr('B · แบ่งเท่ากัน','B · Equal basket'),trend:tr('C · ราคาขึ้นใน 24 ชม.','C · Positive 24h'),hold:tr('D · ซื้อถือ 5%','D · Hold 5%'),cash:tr('E · เงินสด','E · Cash')}
 const checks:Record<string,string>={...names,count:tr('ต่ำกว่า 50 รายการ','Under 50 entries'),dates:tr('ต่ำกว่า 20 วันเข้า','Under 20 entry days'),halves:tr('กำไรไม่ครบสองครึ่งช่วง','Not profitable in both halves'),drawdown:tr('ขาดทุนเกิน 30%','Drawdown over 30%'),stress:tr('ต้นทุนสูงแล้วไม่มีกำไร','No stressed profit')}
 const methods={walk:tr('Phase 80 · รายเดือน','Phase 80 · Monthly'),fixed:tr('Phase 79 · คงที่','Phase 79 · Frozen'),original:tr('Phase 74 · กฎเดิม','Phase 74 · Original')}
 const periods={first:tr('ม.ค.–เม.ย. 2024','Jan–Apr 2024'),second:tr('พ.ค.–ส.ค. 2024','May–Aug 2024')}
 const tabs=(items:Record<string,string>,value:string,change:(k:string)=>void)=><div className="meta-nav my-3 flex-wrap">{Object.entries(items).map(([k,v])=><button key={k} aria-pressed={value===k} onClick={()=>change(k)}>{v}</button>)}</div>
 const panels=report.panels[group],p=panels[period],r=p.results[method]
 const pct=(v:number)=>f(100*v,2)+'%'
 const signed=(v:number)=><strong className={v<0?'h-down':v>0?'h-up':''}>{v>0?'+':''}{f(v,2)}</strong>
 const pass=Object.values(report.panels.extension).every(x=>!x.results.walk.failed.length)
 const gap=r.scores.selected.curve.map((v,i)=>v-r.scores.basket.curve[i])
 const scale=Math.max(1,...gap.map(Math.abs))
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">85 · {tr('วิจัยย้อนหลัง','Historical study')}</span>
 <a className="h-up" href={routes[84]}>Phase 84 ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('บอตเลือกเหรียญได้ดีกว่ากระจายซื้อไหม','Does asset selection beat the basket?')}</h1>
 <p>{tr('ผลหลัก · Phase 80 ในกลุ่มเพิ่มทั้งสองช่วง','Primary test · Phase 80 in both extension windows')} · <b className="gold">{pass?tr('ผ่านเกณฑ์วิจัย','Research checks passed'):tr('ยังไม่ผ่านเกณฑ์','Insufficient evidence')}</b></p></div></div>
 <section className="panel panel-pad">
 {tabs({extension:tr('กลุ่มเพิ่ม · อันดับ 16–22','Extension · Ranks 16–22'),original:tr('กลุ่มเดิม · อันดับ 1–15','Reused · Ranks 1–15')},group,choose)}
 {tabs(methods,method,pick)}
 {tabs(periods,period,select)}
 <p className="hint">{p.symbols.map(k=>k.replace(/USDT$/,'')).join(' · ')}</p>
 <div className="grid gap-3 sm:grid-cols-3 my-4">
 <div><p>{tr('ส่วนต่าง A ลบ B · USDT','A minus B · USDT')}</p><div className="text-2xl">{signed(r.difference)}</div></div>
 <div><p>{tr('เลือกได้ดีกว่าตะกร้า','Outperformed basket')}</p><strong className="text-2xl">{r.better} / {r.n}</strong></div>
 <div><p>{tr('วันเข้าเทรด UTC','UTC entry days')}</p><strong className="text-2xl">{r.dates}</strong></div>
 </div>
 <h2>{tr('ส่วนต่างมูลค่าพอร์ตสิ้นวัน · USDT','Day-end equity difference · USDT')}</h2>
 <svg role="img" aria-label={tr('เหนือเส้นศูนย์เมื่อ A นำ B','Above zero when A leads B')} viewBox="0 0 900 160" preserveAspectRatio="none" className="w-full h-40">
 <line x1="0" x2="900" y1="80" y2="80" stroke="#94a3b8" strokeDasharray="5 5"/>
 <polyline points={gap.map((v,i)=>[900*i/(gap.length-1),80-75*v/scale].join(',')).join(' ')} fill="none" stroke="#52e3bf" strokeWidth="2"/>
 </svg>
 <p className="hint">{tr('เหนือเส้นประคือ A นำ B · ต่ำสุด / สูงสุด','Above dashed line means A leads B · Min / max')} {signed(Math.min(...gap))} / {signed(Math.max(...gap))} USDT</p>
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('ทุนจำลองวิธีละ 10,000 USDT','10,000 simulated USDT per portfolio')}</h2>
 <div className="table-scroll"><table><thead><tr>{[tr('วิธี','Method'),tr('สุทธิ USDT','Net USDT'),tr('ผลตอบแทน','Return'),tr('ต้นทุน ×1.5','Stress ×1.5'),tr('ขาดทุนสูงสุด','Drawdown'),tr('ต้นทุน USDT','Costs USDT'),tr('ยอดซื้อรวม','Total buys'),tr('ครั้งซื้อ','Buys'),tr('ชน SL','Stops')].map(v=><th key={v}>{v}</th>)}</tr></thead>
 <tbody>{Object.entries(r.scores).map(([k,s])=><tr key={k}><td>{names[k]}</td><td>{signed(10000*s.net)}</td><td>{pct(s.net)}</td><td>{pct(s.stress)}</td><td>{pct(s.dd)}</td><td>{f(s.cost,2)}</td><td>{f(s.spent,2)}</td><td>{s.orders}</td><td>{s.stops}</td></tr>)}</tbody></table></div>
 <p className="gold">{tr('ขอบล่างผลตอบแทนสัมพัทธ์ A เทียบ B เมื่อต้นทุนสูง','Stressed lower bound for A relative to B')} {pct(r.bounds.basket)}</p>
 <p>{tr('ข้อที่ไม่ผ่านหรือวิธีที่ยังชนะไม่ได้ตามเกณฑ์','Failed checks or comparisons')} · {r.failed.map(k=>checks[k]).join(' · ')||'—'}</p>
 <details className="mt-4"><summary>{tr('วิธีอ่านผลและข้อจำกัด','Method and limitations')}</summary>
 <p>{tr('A และ B เข้าพร้อมกัน ใช้งบเท่ากันทุกคู่ B รวมเหรียญที่ A เลือกด้วย แต่ละเหรียญขายตามกฎของตัวเอง C แบ่งซื้อเฉพาะเหรียญที่ขึ้นใน 24 ชั่วโมงและพักเงินเมื่อไม่มี D ซื้อครั้งเดียว E พักเงินตลอด','A and B share entry times and budgets. B includes A’s asset. Each leg exits independently. C splits among positive 24h movers or stays flat. D buys once. E stays in cash.')}</p>
 <p>{tr('คิดค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อข้าง สุ่มซ้ำแบบจับคู่ช่วงละ 14 วัน 20,000 ครั้ง ขอบล่าง 0.05/28 ต้องเป็นบวกพร้อมผลสุทธิเหนือคู่เทียบ','Fees 0.10% and slippage 0.05% per side. Require higher net returns and positive stressed bounds using 20,000 paired 14-day block draws at 0.05/28.')}</p>
 <p>{tr('กลุ่มเพิ่มใช้เหรียญคนละชุดในช่วงปีเดิม ขนาดซื้อเป็นแบบจำลอง ไม่ยืนยันราคาที่จับคู่ได้จริง ไม่มีการส่งคำสั่ง','Extension uses different assets over previously studied dates. Simulated sizes and fills. No orders sent.')}</p>
 </details></section></main>
}
