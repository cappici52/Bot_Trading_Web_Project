import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Row={t:number;symbol:string;net:number;x:number[]|null;score:number|null;keep:boolean}
type Stats={n:number;big:number;losses:number;net?:number;stress?:number;cost?:number;dd?:number}
type Panel={rows:Row[];auc:number|null;original:Stats;kept:Stats;cash?:number;edge?:number;failed?:string[]}
type Report={model:{cut:number};panels:Record<string,Panel>;passed:boolean}

function median(rows:Row[],i:number){
 const v=rows.flatMap(r=>r.x?[r.x[i]]:[]).sort((a,b)=>a-b)
 return v.length?(v[Math.floor((v.length-1)/2)]+v[Math.floor(v.length/2)])/2:null
}

export default function Phase79(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,choose]=useState('test'),[filter,show]=useState('all')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study79.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!report)return <main className="workspace">{report===null?tr('ยังไม่มีรายงาน โปรดรัน python -m server.phase79','Report unavailable. Run python -m server.phase79'):'…'}</main>
 const periods:Record<string,string>={train:tr('ฝึก 2021–2023','Training 2021–2023'),dev:tr('ประเมิน 2024','Evaluation 2024'),test:tr('ประเมิน ม.ค.–ก.ค. 2025','Evaluation Jan–Jul 2025')}
 const gates:Record<string,string>={auc:'AUC > 0.5',lift:tr('สัดส่วนกำไรก้อนใหญ่เพิ่ม','Higher large-win rate'),coverage:tr('ข้อมูลครบ ≥99% และไม่มีสัญญาณขาด','≥99% coverage and no missing inputs'),count:tr('≥50 เทรด','≥50 trades'),dates:tr('เข้า ≥20 วัน','≥20 dates'),halves:tr('บวกทั้งสองครึ่ง','Positive halves'),stress:tr('บวกเมื่อต้นทุนสูง','Positive under stress'),dd:tr('ขาดทุนสูงสุด ≤30%','Drawdown ≤30%'),cash:tr('ขอบล่างเทียบเงินสดบวก','Positive lower bound vs cash'),edge:tr('ขอบล่างเทียบ Phase 74 บวก','Positive lower bound vs Phase 74')}
 const names=[tr('เหรียญ 24 ชม.','Asset 24h'),tr('ปริมาณ 1 ชม. / มัธยฐาน 24 ชม. ก่อนหน้า','1h volume / prior 24h median'),tr('ความผันผวนรายชั่วโมง 24 ชม.','24h hourly volatility'),'BTC 24h',tr('สัดส่วนซื้อเชิงรุก BTC 1 ชม.','BTC 1h taker buy share')]
 const {panels,model}=report,p=panels[period]
 const pct=(n?:number|null)=>n==null?'—':f(100*n,2)+'%'
 const field=(n:number|null,i:number)=>i===1&&n!=null?f(n,2)+'×':pct(n)
 const head=(a:string[])=><thead><tr>{a.map(k=><th key={k}>{k}</th>)}</tr></thead>
 const big=p.rows.filter(r=>r.net>.1),loss=p.rows.filter(r=>r.net<0)
 const groups:Record<string,[string,Row[]]>={all:[tr('ทั้งหมด','All'),p.rows],kept:[tr('ผ่านตัวกรอง','Kept'),p.rows.filter(r=>r.keep)],miss:[tr('กำไรก้อนใหญ่ที่พลาด','Missed large wins'),big.filter(r=>!r.keep)],loss:[tr('ขาดทุนที่ผ่านตัวกรอง','Kept losses'),loss.filter(r=>r.keep)]}
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">79 · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 <a className="h-up" href={routes[80]}>Phase 80 ↗</a>
 <a className="h-up" href={routes[78]}>Phase 78 ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('สัญญาณก่อนกำไรก้อนใหญ่','Signals before large wins')}</h1>
 <p>BTC · ETH · SOL · {tr('กำไรสุทธิเกิน 10% หลังขายตาม Phase 74 ข้อมูลเคยใช้วิจัยแล้ว ไม่มีคำสั่งสด','Realized net above 10% under Phase 74 exits. Previously studied data. No live orders.')}</p></div></div>
 <section className="panel panel-pad">
 <h2 className={report.passed?'h-up':'gold'}>{report.passed?tr('ผ่านทั้งสองช่วงประเมิน','Passed both evaluations'):tr('ยังไม่ผ่านเกณฑ์ครบทั้งสองช่วง','Did not pass both evaluations')}</h2>
 <div className="table-scroll"><table>{head([tr('เลือกช่วง','Select period'),'AUC',tr('เก็บกำไรก้อนใหญ่ได้','Large wins kept'),tr('สุทธิเดิม','Original net'),tr('สุทธิหลังกรอง','Filtered net')])}
 <tbody>{Object.entries(periods).map(([k,v])=>{
 const a=panels[k]
 return <tr key={k} className={period===k?'h-selected':''}><td><button aria-pressed={k===period} onClick={()=>{choose(k);show('all')}}>{v}</button></td>
 <td>{a.auc==null?'—':f(a.auc,3)}</td><td>{a.kept.big}/{a.original.big}</td><td>{pct(a.original.net)}</td><td>{pct(a.kept.net)}</td></tr>})}</tbody></table></div>
 <p className="hint">{tr('AUC วัดการจัดอันดับเทรดที่กำไรเกิน 10% เทียบกับรายการอื่น 0.5 เท่ากับสุ่ม ไม่ใช่อัตราชนะ','AUC ranks large wins against all other trades. 0.5 is chance. It does not measure win rate.')}</p>
 <details><summary>{tr('วิธีฝึกและประเมิน','Model and evaluation')}</summary>
 <p>{tr('ใช้แท่งปิดก่อนตัดสินใจ หน่วง 1 นาทีก่อนซื้อ ฝึกโลจิสติกแบบ L2 ด้วยข้อมูล 7 ช่วงจนถึงปี 2023 ล็อกค่าเฉลี่ย ส่วนเบี่ยงเบน และมัธยฐานคะแนนก่อนประเมิน เก็บคะแนนตั้งแต่','Closed candles with a one-minute entry delay. L2 logistic regression on seven windows through 2023. Frozen scaling and median training score. Keep logits ≥')} {f(model.cut,4)}</p>
 <p>{tr('พอร์ตจำลองเริ่มช่วงละ 10,000 USDT ใช้สัดส่วนและทางออกเดิม ช่วงฝึกไม่รวมยอดพอร์ต ขอบล่างสุ่มแบบจับคู่ช่วง 14 วัน 20,000 ครั้ง หางล่าง 0.05/28','10,000 simulated USDT per evaluation. Original sizing and exits. No pooled training balance. Lower bounds use 20,000 paired 14-day draws at 0.05/28.')}</p></details>
 </section>
 <section className="panel panel-pad mt-4"><h2>{periods[period]}</h2>
 <div className="table-scroll"><table>{head([tr('พอร์ต','Portfolio'),tr('เทรด','Trades'),tr('กำไร >10%','Net >10%'),tr('สัดส่วน >10%','Share >10%'),tr('ขาดทุน (ครั้ง)','Losses'),tr('ขาดทุนสูงสุด','Drawdown'),tr('ต้นทุน USDT','Costs USDT'),tr('สุทธิเมื่อต้นทุน ×1.5','Net at 1.5× costs')])}
 <tbody>{[p.original,p.kept].map((s,i)=><tr key={i}><td>{i?tr('หลังกรอง','Filtered'):'Phase 74'}</td><td>{s.n}</td><td>{s.big}</td><td>{s.n?pct(s.big/s.n):'—'}</td><td>{s.losses}</td><td>{pct(s.dd)}</td><td>{s.cost==null?'—':f(s.cost,2)}</td><td>{pct(s.stress)}</td></tr>)}</tbody></table></div>
 {p.failed&&<><p>{tr('ขอบล่างเมื่อต้นทุนสูง เทียบเงินสด / Phase 74','Stressed lower bounds vs cash / Phase 74')} · {pct(p.cash)} / {pct(p.edge)}</p>
 <p className="gold">{tr('เกณฑ์ที่ไม่ผ่าน','Unmet gates')} · {p.failed.map(k=>gates[k]).join(' · ')||'—'}</p></>}
 <div className="table-scroll mt-4"><table>{head([tr('มัธยฐานก่อนซื้อ','Pre-entry median'),tr('กำไร >10%','Net >10%')+' ('+big.length+')',tr('ขาดทุน','Losses')+' ('+loss.length+')'])}
 <tbody>{names.map((v,i)=><tr key={i}><td>{v}</td><td>{field(median(big,i),i)}</td><td>{field(median(loss,i),i)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('กรณีกำไร 0–10% ใช้ฝึกและประเมินด้วย แต่ไม่รวมในตารางมัธยฐาน','0–10% outcomes are used in training and evaluation and excluded from the median comparison.')}</p></section>
 <section className="panel panel-pad mt-4"><h2>{tr('ตรวจรายเทรด','Trade journal')}</h2>
 <div className="meta-nav my-3">{Object.entries(groups).map(([k,[v,a]])=><button key={k} aria-pressed={filter===k} onClick={()=>show(k)}>{v} ({a.length})</button>)}</div>
 <div className="table-scroll max-h-96"><table>{head([tr('เวลาเข้า','Entry'),tr('เหรียญ','Asset'),tr('ผ่าน','Kept'),tr('คะแนน','Logit'),tr('สุทธิเดิม','Original net'),...names])}
 <tbody>{groups[filter][1].map(r=><tr key={r.symbol+r.t}><td>{time(r.t)}</td><td>{r.symbol}</td><td>{r.keep?'✓':'–'}</td><td>{r.score==null?'—':f(r.score,4)}</td><td className={r.net<0?'h-down':'h-up'}>{pct(r.net)}</td>{names.map((_,i)=><td key={i}>{field(r.x?.[i]??null,i)}</td>)}</tr>)}</tbody></table></div>
 {!groups[filter][1].length&&<p>{tr('ไม่มีรายการ','No trades')}</p>}</section></main>
}
