import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Asset={net:number;missing:number}
type Score=Asset&{curve:number[];dd:number;stress:number;cost:number;exposure:number;n:number;positive:number}
type Panel={start:number;end:number;scores:Record<string,Score>;bounds:Record<string,Record<string,number>>;assets:Record<string,Record<string,Asset>>}
type Report={panels:Record<string,Panel>;passed:Record<string,boolean>}

export default function Phase83(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,choose]=useState('first'),[bot,pick]=useState('walk'),[ref,compare]=useState('hold')
 const [cursor,move]=useState<number|null>(null)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study83.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!report)return <main className="workspace">{report===null?tr('ยังไม่มีรายงาน โปรดรัน python -m server.phase83','Report unavailable. Run python -m server.phase83'):'…'}</main>
 const periods:Record<string,string>={first:tr('ม.ค.–เม.ย. 2024','Jan–Apr 2024'),second:tr('พ.ค.–ส.ค. 2024','May–Aug 2024')}
 const names:Record<string,string>={cash:tr('เงินสด','Cash'),hold:tr('ซื้อแล้วถือ','Buy and hold'),dca:tr('ทยอยซื้อรายสัปดาห์','Weekly DCA'),sma:'SMA 200',trend:'SMA 20 / 50',original:'Phase 74',fixed:'Phase 79',walk:'Phase 80'}
 const p=report.panels[period],a=p.scores[bot],b=p.scores[ref]
 const pct=(n:number)=>f(n*100,2)+'%'
 const gain=(n:number)=><span className={n<0?'h-down':n>0?'h-up':''}>{pct(n)}</span>
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const last=a.curve.length-1,i=Math.min(cursor??last,last)
 const lo=Math.min(...a.curve,...b.curve)-100,hi=Math.max(...a.curve,...b.curve)+100
 const y=(v:number)=>190*(hi-v)/(hi-lo)+5
 const path=(s:Score)=>s.curve.map((v,j)=>[900*j/last,y(v)].join(',')).join(' ')
 const date=(t:number)=>new Date(t).toISOString().slice(0,10)
 const missing=Object.entries(p.assets).filter(([,v])=>v.sma.missing).map(([k,v])=>k+' · '+v.sma.missing)
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">83 · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 <a className="h-up" href={routes[84]}>Phase 84 ↗</a>
 <a className="h-up" href={routes[82]}>Phase 82 ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('บอตเทียบกับวิธีลงทุนพื้นฐาน','Bots and simple investment strategies')}</h1>
 <p>{tr('เงินจำลอง 10,000 USDT แบ่งเท่ากัน 15 เหรียญต่อช่วง ไม่มีคำสั่งสด','10,000 simulated USDT split equally across 15 assets per period. No live orders.')}</p></div></div>
 <section className="panel panel-pad">
 <h2 className="gold">{Object.values(report.passed).some(Boolean)?Object.keys(report.passed).filter(k=>report.passed[k]).map(k=>names[k]).join(' · ')+tr(' ผ่าน',' passed'):tr('ยังไม่มีบอตชนะครบทุกวิธีทั้งสองช่วงตามเกณฑ์','No bot cleared all five comparisons in both periods')}</h2>
 <div className="meta-nav my-3">{Object.entries(periods).map(([k,v])=><button key={k} aria-pressed={period===k} onClick={()=>{choose(k);move(null)}}>{v}</button>)}</div>
 <p>{date(p.start)} – {date(p.end-1)} UTC · {tr('เลือกบอตหนึ่งตัวและวิธีพื้นฐานหนึ่งวิธีเพื่อเทียบกราฟ','Choose one bot and one benchmark to compare')}</p>
 <div className="table-scroll"><table>{head([tr('วิธี','Strategy'),tr('สุทธิ','Net'),tr('ขาดทุนสูงสุด','Drawdown'),tr('ลงทุนเฉลี่ย','Avg invested'),tr('สุทธิที่ต้นทุน ×1.5','Net at 1.5× costs'),tr('ต้นทุน USDT','Costs USDT'),tr('ครั้งที่ซื้อ','Buys'),tr('เหรียญที่บวก','Profitable assets')])}
 <tbody>{Object.entries(p.scores).sort(([,u],[,v])=>v.net-u.net).map(([k,s])=><tr key={k} className={k===bot||k===ref?'h-selected':''}>
 <td><button aria-pressed={k===bot||k===ref} onClick={()=>k in p.bounds?pick(k):compare(k)}>{names[k]}</button></td><td>{gain(s.net)}</td><td>{pct(s.dd)}</td><td>{pct(s.exposure)}</td><td>{gain(s.stress)}</td><td>{f(s.cost,2)}</td><td>{s.n}</td><td>{s.positive}/15</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('วัดการขาดทุนจากยอดสูงสุดและสัดส่วนที่ลงทุนจากยอดรวมสิ้นวัน บอตอาจเสี่ยงน้อยลงเพราะถือเงินสดมากกว่า','Drawdown and average invested share use day-end balances. Holding more cash can reduce risk.')}</p>
 {missing.length>0&&<p className="gold">{tr('SMA 200 ถือเงินสดระหว่างรอประวัติครบ (วัน)','SMA 200 cash during incomplete warm-up (days)')} · {missing.join(' · ')}</p>}
 <details><summary>{tr('กฎและต้นทุน','Rules and costs')}</summary>
 <p>{tr('กันสองวันแรกเตรียมข้อมูล ซื้อครั้งเดียว หรือแบ่งเงินต้นซื้อเท่ากันทุก 7 วันโดยไม่เติมเงิน ถือเมื่อราคาปิดเหนือ SMA 200 วัน หรือเมื่อ SMA 20 วันเหนือ SMA 50 วันตามวิธีที่เลือก ใช้เฉพาะแท่งปิด ซื้อขายเวลา 00:01 UTC และปิดสถานะคงเหลือที่ราคาเปิดนาทีสุดท้าย เงินสดไม่มีดอกเบี้ย','Two warm-up days. Buy once or invest equal portions of starting cash every seven days. The SMA rules hold while the prior close exceeds SMA 200 or SMA 20 exceeds SMA 50 respectively. Daily orders at 00:01 UTC. Liquidate at the last minute open. Cash earns no interest.')}</p>
 <p>{tr('บอตใช้กฎ Phase 81 คิดค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อข้างทุกวิธี ต้องชนะสุทธิและมีขอบล่างเมื่อต้นทุนสูงเป็นบวกทุกคู่ สุ่มช่วง 14 วันแบบจับคู่ 20,000 ครั้ง หางล่าง 0.05/30 ข้อมูลเคยใช้วิจัยแล้ว','Bots retain Phase 81 rules. All fills include fees of 0.10% and slippage of 0.05% per side. Require positive net differences and stressed lower bounds for all pairs. 20,000 paired 14-day draws at 0.05/30 on reused data.')}</p></details>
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
 <div className="table-scroll max-h-96"><table>{head([tr('เหรียญ','Asset'),names[bot],names[ref],tr('ส่วนต่าง (จุดเปอร์เซ็นต์)','Difference (pp)')])}
 <tbody>{Object.entries(p.assets).map(([k,v])=><tr key={k}><td>{k}</td><td>{gain(v[bot].net)}</td><td>{gain(v[ref].net)}</td><td>{f(100*(v[bot].net-v[ref].net),2)}</td></tr>)}</tbody></table></div>
 </section></main>
}
