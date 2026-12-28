import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Detail={parts:Record<string,number>;avgNotional:number;net:number}
type Score={curve:number[];net:number;dd:number;stress:number;cost:number;exposure:number;missing:number;vol:number;sharpe:number|null;sortino:number|null;detail?:Detail}
type Panel={start:number;end:number;scores:Record<string,Score>;bounds:Record<string,Record<string,number>>}
type Report={panels:Record<string,Panel>;passed:Record<string,boolean>}

export default function Phase84(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,choose]=useState('first'),[bot,pick]=useState('walk'),[ref,compare]=useState('hold5')
 const [cursor,move]=useState<number|null>(null)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study84.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!report)return <main className="workspace">{report===null?tr('ยังไม่มีรายงาน โปรดรัน python -m server.phase84','Report unavailable. Run python -m server.phase84'):'…'}</main>
 const periods:Record<string,string>={first:tr('ม.ค.–เม.ย. 2024','Jan–Apr 2024'),second:tr('พ.ค.–ส.ค. 2024','May–Aug 2024')}
 const names:Record<string,string>={cash:tr('เงินสด','Cash'),hold:tr('ถือ 25%','Hold 25%'),hold5:tr('ถือ 5%','Hold 5%'),hold10:tr('ถือ 10%','Hold 10%'),dca:tr('ทยอยซื้อรายสัปดาห์','Weekly DCA'),sma:'SMA 200',trend:'SMA 20 / 50',original:'Phase 74',fixed:'Phase 79',walk:'Phase 80'}
 const p=report.panels[period],a=p.scores[bot],b=p.scores[ref]
 const pct=(n:number)=>f(n*100,2)+'%'
 const gain=(n:number)=><span className={n<0?'h-down':n>0?'h-up':''}>{pct(n)}</span>
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const last=a.curve.length-1,i=Math.min(cursor??last,last)
 const lo=Math.min(...a.curve,...b.curve)-100,hi=Math.max(...a.curve,...b.curve)+100
 const y=(v:number)=>190*(hi-v)/(hi-lo)+5
 const path=(s:Score)=>s.curve.map((v,j)=>[900*j/last,y(v)].join(',')).join(' ')
 const date=(t:number)=>new Date(t).toISOString().slice(0,10)
 const components:Record<string,string>={market:tr('ตลาด','Market'),timing:tr('จังหวะ','Timing'),selection:tr('เลือกเหรียญ','Selection'),execution:tr('ผลจากจุดหยุด','Stop fill'),cost:tr('ต้นทุน','Costs')}
 const ratio=(n:number|null)=>n==null?'—':f(n,2)
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">84 · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 <a className="h-up" href={routes[85]}>Phase 85</a>
 <a className="h-up" href={routes[83]}>Phase 83 ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('ความเสี่ยงและที่มาของผลตอบแทน','Risk and return attribution')}</h1>
 <p>{tr('เงินจำลอง 10,000 USDT แบ่งเท่ากัน 15 เหรียญต่อช่วง ไม่มีคำสั่งสด','10,000 simulated USDT split equally across 15 assets per period. No live orders.')}</p></div></div>
 <section className="panel panel-pad">
 <h2 className="gold">{Object.values(report.passed).some(Boolean)?Object.keys(report.passed).filter(k=>report.passed[k]).map(k=>names[k]).join(' · ')+tr(' ผ่าน',' passed'):tr('ยังไม่มีบอตชนะครบทุกวิธีทั้งสองช่วงตามเกณฑ์','No bot cleared all seven comparisons in both periods')}</h2>
 <div className="meta-nav my-3">{Object.entries(periods).map(([k,v])=><button key={k} aria-pressed={period===k} onClick={()=>{choose(k);move(null)}}>{v}</button>)}</div>
 <p>{date(p.start)} – {date(p.end-1)} UTC · {tr('เลือกบอตหนึ่งตัวและวิธีพื้นฐานหนึ่งวิธีเพื่อเทียบกราฟ','Choose one bot and one benchmark to compare')}</p>
 <div className="table-scroll"><table>{head([tr('วิธี','Strategy'),tr('สุทธิ','Net'),tr('ขาดทุนสูงสุด','Drawdown'),tr('ลงทุนเฉลี่ย','Avg invested'),tr('สุทธิที่ต้นทุน ×1.5','Net at 1.5× costs'),tr('ต้นทุน USDT','Costs USDT'),tr('ผันผวนต่อปี','Annual volatility'),'Sharpe','Sortino'])}
 <tbody>{Object.entries(p.scores).sort(([,u],[,v])=>v.net-u.net).map(([k,s])=><tr key={k} className={k===bot||k===ref?'h-selected':''}>
 <td><button aria-pressed={k===bot||k===ref} onClick={()=>k in p.bounds?pick(k):compare(k)}>{names[k]}</button></td><td>{gain(s.net)}</td><td>{pct(s.dd)}</td><td>{pct(s.exposure)}</td><td>{gain(s.stress)}</td><td>{f(s.cost,2)}</td><td>{pct(s.vol)}</td><td>{ratio(s.sharpe)}</td><td>{ratio(s.sortino)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('วัดการขาดทุนจากยอดสูงสุดและสัดส่วนที่ลงทุนจากยอดรวมสิ้นวัน บอตอาจเสี่ยงน้อยลงเพราะถือเงินสดมากกว่า','Drawdown and average invested share use day-end balances. Holding more cash can reduce risk.')}</p>
 {p.scores.sma.missing>0&&<p className="gold">SMA 200 · FTT · {tr('รอประวัติครบ','Incomplete history')} {p.scores.sma.missing} {tr('วัน','days')}</p>}
 <details><summary>{tr('กฎและต้นทุน','Rules and costs')}</summary>
 <p>{tr('จำกัดเงินซื้อตอนเข้าไม่เกิน 25% ของเงินแต่ละเหรียญ DCA แบ่ง 25% ของเงินต้นซื้อทุก 7 วัน สัดส่วนหลังราคาขยับอาจเกินเพดานนี้ได้ เทียบเพิ่มกับซื้อแล้วถือ 5% และ 10% เงินสดไม่รับดอกเบี้ย','Entry budgets are capped at 25% per asset. DCA splits 25% of starting cash into weekly purchases. Price moves can raise exposure above the cap. Additional controls invest 5% or 10% once. Cash earns zero.')}</p>
 <p>{tr('Sharpe ใช้ความผันผวนรายวันทั้งหมด Sortino วัดเฉพาะส่วนต่ำกว่าศูนย์ ทั้งคู่ปรับเป็นรายปีด้วยตัวคูณ √365 ขีดหมายถึงคำนวณไม่ได้ ตัวเลขจากช่วงสั้นอาจไม่เสถียร','Sharpe uses daily sample volatility. Sortino uses the root mean square of downside returns across all days. Both use a zero target and √365 annualization. A dash means undefined. Short samples can be unstable.')}</p>
 <p>{tr('บอตใช้กฎ Phase 81 คิดค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อข้างทุกวิธี ต้องชนะสุทธิและมีขอบล่างเมื่อต้นทุนสูงเป็นบวกทุกคู่ สุ่มช่วง 14 วันแบบจับคู่ 20,000 ครั้ง หางล่าง 0.05/42 ข้อมูลเคยใช้วิจัยแล้ว','Bots retain Phase 81 rules. All fills include fees of 0.10% and slippage of 0.05% per side. Require positive net differences and stressed lower bounds for all pairs. 20,000 paired 14-day draws at 0.05/42 on reused data.')}</p></details>
 </section>
 <section className="panel panel-pad mt-4"><h2>{names[bot]} vs {names[ref]}</h2>
 <p>{tr('ส่วนต่างสุทธิ','Net difference')} {f(100*(a.net-b.net),2)} {tr('จุดเปอร์เซ็นต์','pp')} · {tr('ขอบล่างผลตอบแทนสัมพัทธ์เมื่อต้นทุนสูง','Stressed relative return lower bound')} {gain(p.bounds[bot][ref])}</p>
 <div className="flex flex-wrap gap-4 my-3"><b>{date(p.start+i*86400000)} UTC</b><span className="h-up">{names[bot]} · {f(a.curve[i],2)}</span><span className="gold">{names[ref]} · {f(b.curve[i],2)}</span></div>
 <svg role="img" aria-label={tr('มูลค่าพอร์ต USDT','Equity in USDT')} viewBox="0 0 900 200" preserveAspectRatio="none" className="w-full h-52"
 onPointerMove={e=>{const box=e.currentTarget.getBoundingClientRect();move(Math.max(0,Math.round((e.clientX-box.left)*last/box.width)))}} onPointerLeave={()=>move(null)}>
 <line x1="0" x2="900" y1={y(10000)} y2={y(10000)} stroke="#94a3b8" strokeDasharray="5 5"/>
 <polyline points={path(b)} fill="none" stroke="#fbbf24" strokeWidth="2"/>
 <polyline points={path(a)} fill="none" stroke="#52e3bf" strokeWidth="2"/>
 <line x1={i*900/last} x2={i*900/last} y1="0" y2="200" stroke="#94a3b8"/></svg>
 </section>
 {a.detail&&<section className="panel panel-pad mt-4"><h2>{tr('แยกผลสุทธิ','Net return breakdown')} · {names[bot]} · USDT</h2>
 <p>{tr('เงินตามราคาเข้าเฉลี่ยถ่วงเวลาถือ','Time-weighted entry notional')} {f(a.detail.avgNotional,2)} USDT · {tr('เทียบตะกร้า 15 เหรียญเท่ากันเสมอ','Always relative to the equal-weight 15-asset basket')}</p>
 <div className="table-scroll"><table>{head([...Object.values(components),tr('สุทธิ','Net')])}
 <tbody><tr>{[...Object.keys(components).map(k=>a.detail!.parts[k]),a.detail.net].map((v,j)=><td key={j} className={v<0?'h-down':'h-up'}>{f(v,2)}</td>)}</tr></tbody></table></div>
 <p className="hint">{tr('ตลาดคือผลของการถือทั้งตะกร้าด้วยเงินเฉลี่ย จังหวะคือส่วนต่างจากการถือตะกร้าเฉพาะช่วงที่บอตเข้าออก เลือกเหรียญคือผลต่างของเหรียญจริงเทียบกับตะกร้าในช่วงเดียวกัน','Market is the basket held throughout at average notional. Timing measures the difference from holding that basket during bot trades. Selection compares the chosen assets with the basket over identical intervals.')}</p>
 <p className="hint">{tr('เมื่อชนจุดหยุด ใช้ราคาเปิดนาทีถัดไปเทียบทุกเหรียญแล้วแยกส่วนต่างของราคาขายจำลอง การแยกผลย้อนหลังนี้ใช้เวลาออกจริง จึงไม่ยืนยันความสามารถในการทำนาย','For stops we compare at the next minute open and isolate the fill difference. This retrospective attribution uses realized exits and cannot prove predictive skill.')}</p>
 </section>}
 </main>
}
