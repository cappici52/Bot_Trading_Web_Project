import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Decision={t:number;symbol:string;change:number|null;volatility:number|null;state:string;weight:number;rule:string
 trade:null|{pnl:number;exit:number;budget:number;why:string}}
type Account={n:number;days:number;final:number;net:number;dd:number;stress:number;wins:number;costs:number;curve:number[];halves:number[]}
type Panel={start:number;end:number;decisions:Decision[];scores:Record<string,Account>;limits:Record<string,number>;failed:string[];coverage:Record<string,number>}
type Report={panels:Record<string,Panel>;passed:boolean}

export default function Phase74(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,change]=useState('test'),[filter,show]=useState('all')
 const [reference,compare]=useState('stop5'),[cursor,move]=useState<number|null>(null)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study74.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!report)return <main className="workspace">{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</main>
 const p=report.panels[period],a=p.scores.adaptive,b=p.scores[reference]
 const periods:Record<string,string>={dev:'2024',test:tr('ตรวจซ้ำ 2025','Validation 2025'),q2:'Q2 2022',q322:'Q3 2022',q123:'Q1 2023',q4:'Q4 2023'}
 const label:Record<string,string>={
  adaptive:tr('ปรับตามตลาด','Adaptive'),hold:tr('ถือครบ 7 วัน','Hold 7 days'),stop5:'SL 5%',matched:tr('น้ำหนักเดียวกัน + SL 5%','Matched size + SL 5%'),
  strong:tr('ขึ้นแรง','Strong up'),up:tr('ขาขึ้น','Up'),range:tr('ในกรอบ','Range'),down:tr('ขาลง','Down'),volatile:tr('ผันผวนสูง','High volatility'),
  missing:tr('ข้อมูลขาด','Missing'),skip:tr('งดเข้า','Skip'),all:tr('ทั้งหมด','All'),cash:tr('เงินสด','Cash'),
  count:tr('≥50 เทรด','≥50 trades'),days:tr('≥20 วันเข้า','≥20 entry dates'),coverage:tr('ข้อมูลครบ ≥99% และจำแนกได้ทุกครั้ง','≥99% coverage and no missing regimes'),
  halves:tr('บวกทั้งสองครึ่ง','Positive in both halves'),dd:tr('ขาดทุนจากยอดสูงสุด ≤30%','Drawdown ≤30%'),stress:tr('บวกเมื่อต้นทุนสูง','Positive under stress')}
 const date=(t:number)=>new Date(t).toISOString().slice(0,10)
 const pct=(x:number|null,d=2)=>x==null?'—':f(x*100,d)+'%'
 const gain=(x:number,amount=false)=><span className={x>0?'h-up':x<0?'h-down':''}>{amount?f(x,2):pct(x)}</span>
 const head=(cols:string[])=><thead><tr>{cols.map(k=><th key={k}>{k}</th>)}</tr></thead>
 const last=a.curve.length-1,i=Math.min(cursor??last,last)
 const low=Math.min(...a.curve,...b.curve)-100,high=Math.max(...a.curve,...b.curve)+100
 const y=(v:number)=>200*(high-v)/(high-low)
 const path=(s:Account)=>s.curve.map((v,j)=>[900*j/last,y(v)].join(',')).join(' ')
 const states=['strong','up','range','down','volatile','missing']
 const lines=p.decisions.filter(d=>filter==='all'||(filter==='skip'?!d.trade:d.state===filter)).reverse()
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">74 · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 <a className="h-up" href={routes[75]}>{tr('กรองหลายกรอบเวลา','Timeframe filters')} ↗</a>
 <a className="h-up" href={routes[73]}>{tr('กฎขายเดิม','Exit rules')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('พอร์ตปรับตามสภาพตลาด','Adaptive portfolio')}</h1>
 <p>BTC · ETH · SOL / USDT · {tr('เริ่มแต่ละช่วงด้วยเงินจำลอง 10,000 USDT ไม่มีการส่งคำสั่ง','Each period starts with 10,000 simulated USDT. No orders.')}</p></div></div>
 <section className="panel panel-pad">
 <h2 className={report.passed?'h-up':'gold'}>{report.passed?tr('ผ่านสองช่วงหลัก','Passed both primary periods'):tr('ยังไม่ผ่านครบทั้งสองช่วงหลัก','Did not pass both primary periods')}</h2>
 <div className="meta-nav my-4">{Object.entries(periods).map(([k,v])=><button key={k} aria-pressed={k===period} onClick={()=>{change(k);show('all');move(null)}}>{v}</button>)}</div>
 <p>{date(p.start)} – {date(p.end-1)} UTC · {period.startsWith('q')?tr('ตรวจเสริม','Supplementary'):tr('ช่วงหลัก','Primary')} · {tr('ความครบถ้วนต่ำสุด','Minimum coverage')} {pct(Math.min(...Object.values(p.coverage)),3)}</p>
 <div className="hz-grid my-4">{[[tr('มูลค่าพอร์ตปลายช่วง','Final equity'),f(a.final,2)+' USDT'],[tr('ผลสุทธิ','Net return'),pct(a.net)],[tr('ขาดทุนจากยอดสูงสุด','Max drawdown'),pct(a.dd)],[tr('เข้า / สัญญาณ','Entries / signals'),a.n+' / '+p.decisions.length]].map(([k,v])=>
 <div key={k} className="rounded border border-slate-700 p-4"><p className="hint">{k}</p><strong className="text-2xl">{v}</strong></div>)}</div>
 <div className="meta-nav my-3">{['hold','stop5','matched'].map(k=><button key={k} aria-pressed={k===reference} onClick={()=>compare(k)}>{label[k]}</button>)}</div>
 <div className="flex flex-wrap gap-4"><b>{date(p.start+i*86400000)} UTC</b><span className="h-up">{label.adaptive} · {f(a.curve[i],2)}</span><span className="gold">{label[reference]} · {f(b.curve[i],2)}</span></div>
 <svg role="img" aria-label={tr('มูลค่าพอร์ตรายวัน','Daily equity')} viewBox="0 0 900 210" preserveAspectRatio="none" className="w-full h-52"
 onPointerMove={e=>{const box=e.currentTarget.getBoundingClientRect();move(Math.max(0,Math.round((e.clientX-box.left)*last/box.width)))}} onPointerLeave={()=>move(null)}>
 {[50,100,150].map(n=><line key={n} x1="0" x2="900" y1={n} y2={n} stroke="#263945"/>)}
 <line x1="0" x2="900" y1={y(10000)} y2={y(10000)} stroke="#94a3b8" strokeDasharray="5 5"/>
 <polyline points={path(b)} fill="none" stroke="#fbbf24" strokeWidth="2"/>
 <polyline points={path(a)} fill="none" stroke="#52e3bf" strokeWidth="2"/>
 <line x1={i*900/last} x2={i*900/last} y1="0" y2="200" stroke="#94a3b8"/></svg>
 <div className="flex justify-between"><span>{date(p.start)}</span><span>{date(p.end)}</span></div>
 <div className="table-scroll mt-4"><table>{head([tr('วิธี','Method'),tr('ชนะ / เข้า','Wins / entries'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','1.5× costs'),tr('ขาดทุนสูงสุด','Drawdown'),tr('ต้นทุน USDT','Costs USDT')])}
 <tbody>{Object.entries(p.scores).map(([k,v])=><tr key={k} className={k==='adaptive'?'h-selected':''}><td>{label[k]}</td><td>{v.wins}/{v.n}</td><td>{gain(v.net)}</td><td>{gain(v.stress)}</td><td>{pct(v.dd)}</td><td>{f(v.costs,2)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('พอร์ตน้ำหนักเดียวกันใช้วันเข้าและสัดส่วนเท่ากับวิธีปรับตามตลาด แต่ตั้ง SL 5% ทุกครั้ง กราฟรายวัน วัดขาดทุนสูงสุดทุกสิ้นนาที','Matched size follows the same entry times and percentages with SL 5% throughout. Daily chart, minute-end drawdown.')}</p>
 <p>{tr('ครึ่งแรก / ครึ่งหลัง','First / second half')} · {gain(a.halves[0])} / {gain(a.halves[1])}</p>
 <p className="gold">{tr('เกณฑ์ที่ไม่ผ่าน','Unmet criteria')} · {p.failed.map(k=>k in p.limits?tr('ขอบล่างเทียบ ','Lower bound vs ')+label[k]:label[k]).join(' · ')||'—'}</p>
 <details><summary>{tr('ขอบล่างเมื่อต้นทุนสูง','Stressed lower bounds')}</summary>
 {Object.entries(p.limits).map(([k,v])=><p key={k}>{label[k]} · {gain(v)}</p>)}
 <p className="hint">{tr('สุ่มช่วง 14 วันแบบจับคู่ 20,000 ครั้ง ปรับ 28 การเปรียบเทียบ ต้องบวกทุกค่าในสองช่วงหลัก ข้อมูลหลักเคยใช้วิจัยแล้ว','20,000 paired 14-day block draws adjusted for 28 comparisons. All bounds must be positive in both primary periods. Primary histories were studied previously.')}</p></details></section>
 <section className="panel panel-pad mt-4"><h2>{tr('กฎที่ใช้ตอนเข้า','Policy at entry')}</h2>
 <p>{tr('ใช้ผลตอบแทน BTC ใน 24 ชั่วโมงล่าสุด ถ้าส่วนเบี่ยงเบนมาตรฐานผลตอบแทนรายชั่วโมงถึง 1% ให้งดเข้าใหม่ก่อนพิจารณาทิศทาง','Use the last 24h BTC return. Skip new entries first if hourly return standard deviation reaches 1%.')}</p>
 <div className="table-scroll"><table>{head([tr('ตลาด','Market'),'BTC 24h',tr('สัดส่วน','Size'),tr('กฎขาย','Exit'),tr('สัญญาณ','Signals'),tr('สุทธิ USDT','P&L USDT')])}
 <tbody>{states.map((k,j)=>{
 const group=p.decisions.filter(d=>d.state===k)
 return <tr key={k}><td>{label[k]}</td><td>{['≥3%','≥1%, <3%','>−1%, <1%','≤−1%','—','—'][j]}</td><td>{['25%','25%','12.5%','0%','0%','0%'][j]}</td>
 <td>{label[j===0?'hold':j<3?'stop5':'skip']}</td><td>{group.length}</td><td>{group.some(d=>d.trade)?gain(group.reduce((n,d)=>n+(d.trade?.pnl??0),0),true):'—'}</td></tr>})}</tbody></table></div>
 <p className="hint">{tr('ใช้สัญญาณเดิมของ Phase 73 ตรึงกฎเมื่อเข้า รอ 7 วันก่อนเข้าเหรียญเดิมอีกครั้ง ค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อขา','Phase 73 signals with rules frozen at entry. Wait seven days per asset slot. Fees 0.10% and slippage 0.05% per side.')}</p></section>
 <section className="panel panel-pad mt-4"><h2>{tr('ประวัติการตัดสินใจ','Decision history')} · {lines.length}</h2>
 <div className="meta-nav my-3">{['all','skip',...states].map(k=><button key={k} aria-pressed={filter===k} onClick={()=>show(k)}>{label[k]}</button>)}</div>
 <div className="table-scroll max-h-96"><table>{head([tr('เวลา','Time'),tr('เหรียญ','Asset'),tr('ตลาด','Regime'),'BTC 24h',tr('ผันผวน','Volatility'),tr('สัดส่วน','Size'),tr('กฎ','Rule'),tr('ลงทุน USDT','Budget USDT'),tr('เวลาออก','Exit time'),tr('สุทธิ USDT','P&L USDT')])}
 <tbody>{lines.map(d=><tr key={d.t+d.symbol}><td>{time(d.t)}</td><td>{d.symbol}</td><td>{label[d.state]}</td><td>{pct(d.change)}</td><td>{pct(d.volatility)}</td><td>{pct(d.weight,1)}</td><td>{label[d.rule]}</td>
 <td>{d.trade?f(d.trade.budget,2):'—'}</td><td>{d.trade?time(d.trade.exit):'—'}</td><td>{d.trade?gain(d.trade.pnl,true):'—'}</td></tr>)}</tbody></table></div></section></main>
}
