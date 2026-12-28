import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Model='logistic'|'boost'
type Score={n:number;wins:number;net:number;stress:number;gross:number;stops:number}
type Forecast={win:number;stop:number;gain:number;loss:number;ev:number;keep:boolean}
type Detail={symbol:string;created:number;at:number;net:number;stop:boolean;style:string}&Record<Model,Forecast>
type Metric={brier:number;reference:number;ece:number;bins:{n:number;forecast:number;observed:number}[]}
type Audit={metrics:Record<string,Metric>;passed:boolean;checks:Record<string,boolean>;lower:Record<string,number>}
type Fold={start:number;end:number;train:number;purged:number;scores:Record<string,Score>}
type Report={initial:number;pending:number;periods:Record<string,Fold>;scores:Record<string,Score>;details:Detail[];audits:Record<Model,Audit>}

export default function Phase90(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>()
 const [model,choose]=useState<Model>('logistic'),[period,select]=useState('all')
 const [page,move]=useState(0),[symbol,filter]=useState('all')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study90.json',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!data)return <main className="workspace">{data===null?tr('ยังไม่มีรายงาน รัน python -m server.phase90','Report unavailable. Run python -m server.phase90'):'…'}</main>
 const names:Record<string,string>={logistic:'Logistic Regression',boost:'Gradient Boosting',cash:tr('พักเงิน','Cash'),all:tr('รับทุกแผน','All entries'),noBTC:tr('งด BTC','Exclude BTC'),relative:tr('แข็งกว่า BTC · 89','Stronger than BTC · 89')}
 const phases:Record<string,string>={all:tr('รวม 3 รอบ','All folds'),'2024':tr('เม.ย.–ก.ค. 24','Apr–Jul 24'),extra:tr('ส.ค. 24 – มี.ค. 25','Aug 24 – Mar 25'),'2025':tr('เม.ย.–ก.ค. 25','Apr–Jul 25')}
 const targets:Record<string,string>={win:tr('กำไรสุทธิ','Net win'),stop:tr('ชนจุดหยุด','Stop exit')}
 const tests:Record<string,string>={count:tr('จำนวนแผน','Sample size'),positive:tr('กำไรทุกช่วง','Profit in every fold'),calibration:tr('ความแม่นของความน่าจะเป็น','Probability quality'),controls:tr('ชนะตัวเทียบ','Control comparisons')}
 const money=(v:number)=><b className={v<0?'h-down':v>0?'h-up':''}>{v>0?'+':''}{f(v,2)}</b>
 const pct=(n:number)=>f(n*100,2)+'%'
 const head=(labels:string[])=><thead><tr>{labels.map(v=><th key={v}>{v}</th>)}</tr></thead>
 const fold=data.periods[period],scores=fold?.scores??data.scores,a=data.audits[model]
 const rows=data.details.filter(r=>(!fold||(r.at>=fold.start&&r.at<fold.end))&&(symbol==='all'||symbol===r.symbol))
 const size=10,pages=Math.max(1,Math.ceil(rows.length/size))
 const date=(t:number)=>new Date(t).toISOString().slice(0,16).replace('T',' ')
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">90 · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 <a className="h-up" href={routes[91]}>{tr('กู้ผลแผน','Plan recovery')} ↗</a>
 <a className="h-up" href={routes[89]}>Phase 89 ↗</a><a className="h-up" href={routes[35]}>{tr('แผนเทรด','Planner')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('โมเดลประเมินคุณภาพแผน','Plan quality models')}</h1>
 <p>{tr('เรียนจากแผนเก่าที่พ้นระยะถือสูงสุดแล้ว · ทดสอบตามเวลา · หน่วย USDT','Train after the full holding horizon · Chronological replay · USDT')}</p></div></div>
 <section className="panel panel-pad">
 <h2 className="gold">{tr('ผลรวมจากแผนที่ปิดครบ','Closed observations')} · {data.details.length} · {tr('ตัดแผนค้างทุกช่วง','Unresolved across all periods')} {data.pending}</h2>
 <div className="meta-nav my-3 flex-wrap">{['all','2024','extra','2025'].map(k=><button key={k} aria-pressed={k===period} onClick={()=>{select(k);move(0)}}>{phases[k]}</button>)}</div>
 {fold&&<p>{tr('ฝึก','Train')} {fold.train} · {tr('ตัดเพื่อกันข้อมูลทับซ้อน','Purged')} {fold.purged}</p>}
 <div className="table-scroll"><table>{head([tr('วิธี','Method'),tr('ชนะ / เข้า','Wins / entries'),tr('ชนะ','Rate'),tr('ชนจุดหยุด','Stops'),tr('ก่อนต้นทุน','Gross'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','Stress net')])}
 <tbody>{Object.entries(scores).map(([k,v])=><tr key={k} className={k===model?'h-selected':''}><td>{names[k]}</td><td>{v.wins} / {v.n}</td><td>{v.n?pct(v.wins/v.n):'—'}</td><td>{v.stops}</td><td>{money(v.gross)}</td><td>{money(v.net)}</td><td>{money(v.stress)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('จุดหยุดรวมแบบเลื่อนตามราคา จึงปิดเป็นกำไรได้ กฎ Phase 89 เคยใช้ข้อมูลทั้งสามรอบเลือกกฎ ผลรวมแยกแผนที่อาจทับซ้อน ไม่มีพอร์ตร่วม','Stops include profitable trailing exits. Phase 89 was selected on all three windows. Independent plans may overlap. No shared portfolio.')}</p>
 </section>
 <section className="panel panel-pad mt-4">
 <div className="meta-nav my-3 flex-wrap">{(['logistic','boost'] as const).map(k=><button key={k} aria-pressed={k===model} onClick={()=>choose(k)}>{names[k]}</button>)}</div>
 <h2>{tr('ความน่าเชื่อถือรวมสามรอบ','Quality across all folds')} · {a.passed?tr('ผ่านเกณฑ์วิจัย','Research checks passed'):tr('ยังไม่ผ่าน','Not validated')}</h2>
 <p>{Object.entries(a.checks).map(([k,v])=><span className={v?'h-up':'gold'} key={k}>{v?'✓ ':'× '}{tests[k]}　</span>)}</p>
 <div className="table-scroll"><table>{head([tr('สิ่งที่ทำนาย','Target'),'Brier',tr('Brier อัตราชุดฝึก','Training rate Brier'),'ECE'])}
 <tbody>{Object.entries(a.metrics).map(([k,m])=><tr key={k}><td>{targets[k]}</td><td>{f(m.brier,4)}</td><td>{f(m.reference,4)}</td><td>{pct(m.ece)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('Brier วัดความคลาดเคลื่อน ยิ่งต่ำยิ่งดี ต้องต่ำกว่าการใช้อัตราเฉลี่ยชุดฝึก และ ECE ต้องไม่เกิน 5% ทั้งสองเป้าหมาย','Lower Brier is better. Both targets must beat their training-rate baselines with calibration error at most 5%.')}</p>
 <details><summary>{tr('ค่าทำนายเทียบผลจริงและขอบล่าง','Calibration and lower bounds')}</summary>
 {Object.entries(a.metrics).map(([k,m])=><div key={k}><h3>{targets[k]}</h3>
 <div className="table-scroll"><table>{head([tr('จำนวน','Count'),tr('ทำนายเฉลี่ย','Mean prediction'),tr('เกิดจริง','Observed')])}
 <tbody>{m.bins.map((b,i)=><tr key={i}><td>{b.n}</td><td>{pct(b.forecast)}</td><td>{pct(b.observed)}</td></tr>)}</tbody></table></div></div>)}
 <p>{tr('ขอบล่างส่วนต่างสุทธิเมื่อต้นทุนสูง','Stressed net difference lower bounds')}</p>
 {Object.entries(a.lower).map(([k,v])=><p key={k}>{names[k]} · {money(v)}</p>)}
 <p>{tr('ต้องเข้าอย่างน้อย 100 แผนรวม และ 20 แผนต่อรอบ กำไรทั้งสองระดับต้นทุนทุกรอบ ขอบล่างเป็นบวกทุกคู่','Require 100 entries overall, 20 per fold, positive net under both costs each fold and positive lower bounds against every control.')}</p></details>
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('ตรวจรายแผนย้อนหลัง','Historical plan audit')} · {names[model]} · {phases[period]}</h2>
 <p className="gold">{tr('ตัวเลขทดลอง ยังไม่ใช้แนะนำซื้อขายสด','Experimental estimates. Not used for live signals.')}</p>
 <div className="meta-nav my-3 flex-wrap">{['all','BTCUSDT','ETHUSDT','SOLUSDT'].map(k=><button key={k} aria-pressed={k===symbol} onClick={()=>{filter(k);move(0)}}>{k==='all'?tr('ทุกเหรียญ','All assets'):k}</button>)}</div>
 <div className="table-scroll"><table>{head([tr('สร้างแผน UTC','Plan UTC'),tr('เหรียญ','Asset'),tr('โอกาสกำไร','P(win)'),tr('โอกาสชนจุดหยุด','P(stop)'),tr('ถ้าชนะ','If won'),tr('ถ้าแพ้','If lost'),'EV',tr('ผลคัด','Filter'),tr('สุทธิเดิม','Original net'),tr('ชนจุดหยุดจริง','Stopped')])}
 <tbody>{rows.slice(page*size,(page+1)*size).map(r=>{const m=r[model];return <tr key={r.symbol+r.at}><td>{date(r.created)}</td><td>{r.symbol}</td><td>{pct(m.win)}</td><td>{pct(m.stop)}</td><td>{money(m.gain)}</td><td>{money(-m.loss)}</td><td>{money(m.ev)}</td><td>{m.keep?tr('เก็บ','Keep'):tr('ข้าม','Skip')}</td><td>{money(r.net)}</td><td>{r.stop?tr('ใช่','Yes'):tr('ไม่','No')}</td></tr>})}</tbody></table></div>
 <div className="meta-nav my-3"><button disabled={!page} onClick={()=>move(page-1)}>{tr('ก่อนหน้า','Previous')}</button> {page+1} / {pages} <button disabled={page+1>=pages} onClick={()=>move(page+1)}>{tr('ถัดไป','Next')}</button></div>
 <p className="hint">{tr('เก็บเมื่อกำไรคาดหวังสุทธิ (EV) เป็นบวก ใช้กำไรและขาดทุนเฉลี่ยต่อหน่วยเสี่ยงจากชุดฝึก คอลัมน์สุทธิเดิมแสดงผลหากรับแผนนั้นแม้โมเดลข้าม','Keep positive net expected value (EV) using training averages per unit of risk. Original net includes the hypothetical result even for skipped plans.')}</p>
 </section></main>
}
