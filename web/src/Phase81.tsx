import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Result={n:number;big:number;net:number}
type Portfolio=Result&{dates:number;auc:number|null;dd:number;cost:number;stress:number;positive:number;bounds?:Record<string,number>;failed?:string[]}
type Asset={symbol:string;turnover:number;coverage:number;missing:boolean;scores:Record<string,Result>}
type Panel={scores:Record<string,Portfolio>;assets:Asset[];coverage:number}
type Report={passed:Record<string,boolean>;panels:Record<string,Panel>}
const methods=['original','fixed','walk']

export default function Phase81(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,choose]=useState('first'),[method,select]=useState('walk')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study81.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!report)return <main className="workspace">{report===null?tr('ไม่มีรายงานที่ยืนยันแล้ว โปรดรัน python -m server.phase81','Verified report unavailable. Run python -m server.phase81'):'…'}</main>
 const periods:Record<string,string>={first:tr('ม.ค.–เม.ย. 2024','Jan–Apr 2024'),second:tr('พ.ค.–ส.ค. 2024','May–Aug 2024')}
 const names:Record<string,string>={original:'Phase 74',fixed:tr('คงที่ · Phase 79','Fixed · Phase 79'),walk:tr('ฝึกใหม่ · Phase 80','Monthly · Phase 80'),cash:tr('เงินสด','Cash')}
 const gates:Record<string,string>={auc:'AUC > 0.5',lift:tr('สัดส่วนกำไรก้อนใหญ่เพิ่ม','Higher large-win share'),coverage:tr('ครบ ≥99% และไม่มีสัญญาณขาด','≥99% coverage and complete signals'),count:tr('≥50 เทรด','≥50 trades'),dates:tr('เข้า ≥20 วัน','≥20 dates'),halves:tr('บวกทั้งสองครึ่ง','Positive halves'),stress:tr('บวกเมื่อต้นทุนสูง','Positive stress'),dd:tr('ขาดทุนสูงสุด ≤30%','Drawdown ≤30%')}
 const p=report.panels[period],s=p.scores[method]
 const pct=(n:number)=>f(n*100,2)+'%'
 const gain=(v:number)=><span className={v<0?'h-down':v>0?'h-up':''}>{pct(v)}</span>
 const head=(a:string[])=><thead><tr>{a.map(k=><th key={k}>{k}</th>)}</tr></thead>
 const count=new Set(Object.values(report.panels).flatMap(a=>a.assets.map(r=>r.symbol))).size
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">81 · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 <a className="h-up" href={routes[82]}>Phase 82 ↗</a>
 <a className="h-up" href={routes[80]}>Phase 80 ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('ทดสอบกับเหรียญที่ไม่ได้ใช้ฝึก','Testing on unseen assets')}</h1>
 <p>{tr('ฝึกด้วย BTC, ETH, SOL เท่านั้น · เหรียญทดสอบไม่ซ้ำ','Trained only on BTC, ETH and SOL · Unique test assets')} {count} · {tr('เงินจำลอง 10,000 USDT ต่อช่วง ไม่มีคำสั่งสด','10,000 simulated USDT per period. No live orders.')}</p></div></div>
 <section className="panel panel-pad">
 <div className="flex flex-wrap gap-4">{Object.entries(report.passed).map(([k,b])=><strong key={k} className={b?'h-up':'gold'}>{names[k]} · {b?tr('ผ่านทั้งสองช่วง','Passed both periods'):tr('ยังไม่ผ่านครบสองช่วง','Did not pass both periods')}</strong>)}</div>
 <div className="meta-nav my-4">{Object.entries(periods).map(([k,v])=><button key={k} aria-pressed={k===period} onClick={()=>choose(k)}>{v}</button>)}</div>
 <div className="table-scroll"><table>{head([tr('พอร์ต','Portfolio'),tr('เทรด / วันเข้า','Trades / dates'),tr('กำไร >10% (ครั้ง)','Wins >10%'),'AUC',tr('สุทธิ','Net'),tr('สุทธิที่ต้นทุน ×1.5','Net at 1.5× costs'),tr('ขาดทุนสูงสุดรายวัน','Daily drawdown'),tr('ต้นทุน USDT','Costs USDT'),tr('เหรียญที่บวก','Profitable assets')])}
 <tbody>{methods.map(k=>{const v=p.scores[k];return <tr key={k} className={method===k?'h-selected':''}>
 <td><button aria-pressed={method===k} onClick={()=>select(k)}>{names[k]}</button></td>
 <td>{v.n} / {v.dates}</td><td>{v.big}</td><td>{v.auc==null?'—':f(v.auc,3)}</td><td>{gain(v.net)}</td><td>{gain(v.stress)}</td><td>{pct(v.dd)}</td><td>{f(v.cost,2)}</td><td>{v.positive}/{p.assets.length}</td></tr>})}</tbody></table></div>
 <p className="hint">{tr('เลือกพอร์ตเพื่อดูผลรายเหรียญ AUC วัดการจัดอันดับเทรดกำไรสุทธิเกิน 10% เทียบกับเทรดอื่น ค่า 0.5 เท่ากับสุ่ม','Select a portfolio for asset details. AUC ranks net gains above 10% against other entries. Chance is 0.5.')}</p>
 {s.bounds&&<p>{tr('ขอบล่างเมื่อต้นทุนสูง','Stressed lower bounds')} · {Object.entries(s.bounds).map(([k,v])=>names[k]+' '+pct(v)).join(' · ')}</p>}
 {s.failed&&<p className="gold">{tr('เกณฑ์ที่ไม่ผ่าน','Unmet gates')} · {s.failed.map(k=>gates[k]??(tr('ขอบล่างเทียบ ','Bound vs ')+names[k])).join(' · ')||'—'}</p>}
 <details><summary>{tr('การคัดเหรียญและแบ่งทุน','Selection and allocation')}</summary>
 <p>{tr('เลือก 15 อันดับจากรายชื่อ Phase 24 ตามมูลค่าซื้อขายเฉลี่ย 30 วัน UTC ก่อนเริ่มช่วง ต้องมีครบทุกวันและเฉลี่ยอย่างน้อย 10 ล้าน USDT ต่อวัน รายชื่อไม่ได้ครอบคลุมทั้งตลาด กันสองวันแรกเตรียมข้อมูล','Top 15 from the Phase 24 list by prior 30 complete UTC days of turnover, averaging at least 10 million USDT daily. Limited universe. First two days reserved for history.')}</p>
 <p>{tr('แบ่งเงินเท่ากัน 15 ส่วน คิดทบต้นแยกเหรียญ ใช้สัดส่วนเข้าและทางออกเดิมในแต่ละส่วน วัดขาดทุนจากยอดสูงสุดด้วยยอดรวมสิ้นวัน จึงเทียบตรงกับพอร์ตเดิมที่ใช้เงินกองเดียวไม่ได้','15 equal independent balances compound separately using original sizing and exits. Drawdown uses aggregate day-end balances. Earlier shared-capital results are not directly comparable.')}</p>
 <p>{tr('ฝึกใหม่รายเดือนด้วยผลของสามเหรียญฝึกที่ครบ 7 วันก่อนต้นเดือนเท่านั้น สุ่มแบบจับคู่ช่วง 14 วัน 20,000 รอบ หางล่าง 0.05/28','Monthly fits use only the three training assets and seven-day labels completed before the month. Paired 14-day bootstrap, 20,000 draws at 0.05/28.')}</p></details>
 </section>
 <section className="panel panel-pad mt-4"><h2>{names[method]} · {periods[period]}</h2>
 <p>{tr('ความครบถ้วนขั้นต่ำรวม BTC','Minimum coverage including BTC')} {pct(p.coverage)}</p>
 <div className="table-scroll"><table>{head([tr('เหรียญ','Asset'),tr('ล้าน USDT / วัน','Million USDT / day'),tr('ข้อมูลครบ','Coverage'),tr('เทรด','Trades'),tr('กำไร >10% (ครั้ง)','Wins >10%'),'Phase 74','Phase 79','Phase 80'])}
 <tbody>{p.assets.map(a=><tr key={a.symbol}><td>{a.symbol}</td><td>{f(a.turnover/1e6,2)}</td><td>{pct(a.coverage)}{a.missing?' ⚠':''}</td><td>{a.scores[method].n}</td><td>{a.scores[method].big}</td>
 {methods.map(k=><td key={k} className={method===k?'font-bold':''}>{gain(a.scores[k].net)}</td>)}</tr>)}</tbody></table></div>
 <p className="hint">{tr('หากไม่มีเทรด เงินส่วนนั้นอยู่ในรูปเงินสด · ⚠ ข้อมูลสัญญาณขาด','Idle allocations stay in cash · ⚠ Missing signal inputs')}</p></section></main>
}
