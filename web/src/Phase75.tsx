import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Value=number|null
type Account={n:number;days:number;wins:number;net:number;dd:number;stress:number;final:number;costs:number;curve:number[];halves:number[]}
type Signal={t:number;symbol:string;why:string;state:string;week:Value;day:Value;dip:Value;hour:Value;volume:Value;position:Value;prior:Value;result:Value}
type Impact={n:number;avoided:number;missed:number}
type Period={start:number;end:number;coverage:number;scores:Record<string,Account>;rows:Signal[];removed:Impact;breakdown:Record<string,Impact>;edge:number;cash:number;failed:string[]}
type Report={panels:Record<string,Period>;passed:boolean}

export default function Phase75({repeat=false}:{repeat?:boolean}){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,change]=useState(repeat?'repeat':'test'),[filter,show]=useState('all')
 const [stage,select]=useState(repeat?'macro':'full'),[cursor,move]=useState<number|null>(null)
 useEffect(()=>{
  const c=new AbortController()
  fetch(repeat?'/study76.json':'/study75.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[repeat])
 if(!report)return <main className="workspace">{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</main>
 const periods:Record<string,string>={dev:'2024',test:tr('ตรวจซ้ำ 2025','Validation 2025'),q2:'Q2 2022',q322:'Q3 2022',q422:'Q4 2022',q123:'Q1 2023',q323:'Q3 2023',q4:'Q4 2023'}
 const label:Record<string,string>={
  original:'Phase 74',macro:tr('สัปดาห์ + วัน','Week + day'),pullback:tr('เพิ่ม 4 ชม.','Add 4h'),full:tr('ครบทุกกรอบ','All frames'),
  count:tr('อย่างน้อย 50 เทรด','≥50 trades'),days:tr('อย่างน้อย 20 วันเข้า','≥20 dates'),coverage:tr('ข้อมูลครบ ≥99% และไม่มีสัญญาณขาด','≥99% coverage and no missing signals'),
  halves:tr('บวกทั้งสองครึ่ง','Positive in both halves'),dd:tr('ขาดทุนสูงสุด ≤30%','Drawdown ≤30%'),stress:tr('บวกเมื่อต้นทุนสูง','Positive under stress'),
  cash:tr('ขอบล่างเทียบเงินสดบวก','Positive bound vs cash'),edge:tr('ขอบล่างเทียบ Phase 74 บวก','Positive bound vs Phase 74')}
 const reasons:Record<string,string>={all:tr('ทั้งหมด','All'),original:tr('งดตามกฎเดิม','Original skip'),macro:tr('สัปดาห์และวันอ่อนแรง','Weak week and day'),
  pullback:tr('ระยะย่อ 4 ชม.','4h depth'),full:tr('ปิด 15 นาทีไม่ผ่าน','15m close'),missing:tr('ข้อมูลขาด','Missing data'),accepted:tr('เข้า','Entered')}
 if(repeat){delete reasons.pullback;delete reasons.full}
 const p=report.panels[period],selected=p.scores[stage],prior=p.scores.original,full=repeat?p.scores.macro:p.scores.full
 const pct=(n:Value,d=2)=>n==null?'—':f(n*100,d)+'%'
 const gain=(v:Value,money=false)=><span className={v==null?'':v<0?'h-down':v>0?'h-up':''}>{v==null?'—':money?f(v,2):pct(v)}</span>
 const date=(t:number)=>new Date(t).toISOString().slice(0,10)
 const head=(a:string[])=><thead><tr>{a.map(k=><th key={k}>{k}</th>)}</tr></thead>
 const lines=p.rows.filter(r=>filter==='all'||filter===r.why).reverse()
 const last=prior.curve.length-1,i=Math.min(cursor??last,last)
 const low=Math.min(...prior.curve,...selected.curve)-100,high=Math.max(...prior.curve,...selected.curve)+100
 const y=(v:number)=>200*(high-v)/(high-low)
 const path=(a:Account)=>a.curve.map((v,j)=>[900*j/last,y(v)].join(',')).join(' ')
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">{repeat?76:75} · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 {repeat&&<a className="h-up" href={routes[77]}>Phase 77 ↗</a>}
 <a className="h-up" href={routes[repeat?75:76]}>Phase {repeat?75:76} ↗</a>
 <a className="h-up" href={routes[74]}>{tr('พอร์ตเดิม','Original portfolio')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{repeat?tr('ทดสอบซ้ำตัวกรองสัปดาห์และวัน','Week and day replication'):tr('กรองสัญญาณหลายกรอบเวลา','Multi-timeframe filters')}</h1>
 <p>BTC · ETH · SOL / USDT · {tr('ทุนจำลอง 10,000 USDT ต่อช่วง ไม่มีคำสั่งซื้อขาย','10,000 simulated USDT per period. No orders.')}</p></div></div>
 <section className="panel panel-pad">
 <h2 className={report.passed?'h-up':'gold'}>{repeat?(report.passed?tr('ผ่านเกณฑ์ย้อนหลัง','Historical gates passed'):tr('ยังไม่ผ่านเกณฑ์ย้อนหลัง','Historical gates not met')):report.passed?tr('ผ่านสองช่วงหลัก','Passed both main periods'):tr('วิธีครบทุกกรอบยังไม่ผ่านสองช่วงหลัก','Full rule did not pass both main periods')}</h2>
 {repeat?<><p>{tr('ช่วงใหม่สำหรับกฎนี้ ข้อมูลบางส่วนเคยใช้ในงานอื่น ไม่มีการปรับกฎหรือเปิดใช้กับพอร์ตสด','New dates for this rule. Other studies used some of these data. No retuning or live activation.')}</p>
 <p>{tr('ผลต่างสุทธิเทียบ Phase 74','Net difference vs Phase 74')} <b>{f((full.net-prior.net)*100,2)} {tr('จุดเปอร์เซ็นต์','percentage points')}</b> · {full.days} {tr('วันที่เข้าเทรด','entry dates')}</p></>:<div className="meta-nav my-4">{Object.entries(periods).map(([k,v])=><button key={k} aria-pressed={period===k} onClick={()=>{change(k);show('all');move(null)}}>{v}</button>)}</div>}
 {repeat&&<p>{tr('งดเข้าเพราะข้อมูลไม่ครบ','Skipped for missing inputs')} · {p.breakdown.missing.n}</p>}
 <p>{date(p.start)} – {date(p.end-1)} UTC · {period.startsWith('q')?tr('ช่วงตรวจเสริม','Supplementary'):tr('ช่วงหลัก','Primary')} · {tr('ความครบถ้วนต่ำสุด','Minimum coverage')} {pct(p.coverage,3)}</p>
 <div className="table-scroll mt-4"><table>{head([tr('กรองเพิ่มทีละขั้น','Cumulative filters'),tr('ชนะ / เข้า','Wins / entries'),tr('ปิดพอร์ต USDT','Final USDT'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','1.5× costs'),tr('ขาดทุนสูงสุด','Drawdown'),tr('ต้นทุน USDT','Costs USDT')])}
 <tbody>{Object.entries(p.scores).map(([k,v])=><tr key={k} className={k===stage?'h-selected':''} onClick={()=>select(k)}>
 <td><button aria-pressed={k===stage} onClick={()=>select(k)}>{label[k]}</button></td><td>{v.wins}/{v.n}</td><td>{f(v.final,2)}</td><td>{gain(v.net)}</td>
 <td>{gain(v.stress)}</td><td>{pct(v.dd)}</td><td>{f(v.costs,2)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('เลือกแถวเพื่อเทียบยอดรายวันกับ Phase 74 วัดขาดทุนจากยอดสูงสุดทุกสิ้นนาที','Select a row to compare daily balances against Phase 74. Drawdown uses minute-end balances.')}</p>
 <div className="flex flex-wrap gap-4 mt-3"><b>{date(p.start+i*86400000)} UTC</b><span className="h-up">{label[stage]} · {f(selected.curve[i],2)}</span><span className="gold">Phase 74 · {f(prior.curve[i],2)}</span></div>
 <svg role="img" aria-label={tr('มูลค่าพอร์ต','Portfolio value')} viewBox="0 0 900 210" preserveAspectRatio="none" className="w-full h-52"
 onPointerMove={e=>{const box=e.currentTarget.getBoundingClientRect();move(Math.max(0,Math.round((e.clientX-box.left)*last/box.width)))}} onPointerLeave={()=>move(null)}>
 {[50,100,150].map(n=><line key={n} x1="0" x2="900" y1={n} y2={n} stroke="#263945"/>)}
 <line x1="0" x2="900" y1={y(10000)} y2={y(10000)} stroke="#94a3b8" strokeDasharray="5 5"/>
 <polyline points={path(prior)} fill="none" stroke="#fbbf24" strokeWidth="2"/>
 <polyline points={path(selected)} fill="none" stroke="#52e3bf" strokeWidth="2"/>
 <line x1={i*900/last} x2={i*900/last} y1="0" y2="200" stroke="#94a3b8"/></svg>
 <p>{repeat?tr('สัปดาห์ + วัน · ครึ่งแรก / ครึ่งหลัง','Week + day · First / second half'):tr('ครบทุกกรอบ · ครึ่งแรก / ครึ่งหลัง','Full rule · First / second half')} {gain(full.halves[0])} / {gain(full.halves[1])}</p>
 <p>{tr('ขอบล่างเมื่อต้นทุนสูง เทียบเงินสด / Phase 74','Stressed lower bounds vs cash / Phase 74')} · {gain(p.cash)} / {gain(p.edge)}</p>
 <p className="gold">{tr('เกณฑ์ที่ไม่ผ่าน','Unmet criteria')} · {p.failed.map(k=>label[k]).join(' · ')||'—'}</p></section>
 <section className="panel panel-pad mt-4"><h2>{repeat?tr('ผลจากการกรองสัปดาห์และวัน','Week and day impact'):tr('เมื่อกรองครบทุกกรอบ','Full filter impact')} · {p.removed.n} {tr('รายการที่ตัดออก','entries skipped')}</h2>
 <div className="table-scroll"><table>{head([tr('เหตุแรกที่ไม่ผ่าน','First rejection'),tr('จำนวน','Count'),tr('ขาดทุนที่หลบได้ USDT','Losses avoided USDT'),tr('กำไรที่พลาด USDT','Gains missed USDT')])}
 <tbody>{Object.entries({...p.breakdown,all:p.removed}).map(([k,v])=><tr key={k}><td>{reasons[k]}</td><td>{v.n}</td><td>{f(v.avoided,2)}</td><td>{f(v.missed,2)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('คิดจากผลของรายการในพอร์ตเดิมที่ถูกตัดออกเท่านั้น เงินที่ลงในรายการถัดไปอาจเปลี่ยน จึงเทียบยอดนี้กับส่วนต่างพอร์ตโดยตรงไม่ได้','Only skipped trades valued at Phase 74 sizes. Later position sizes change with equity, so these amounts do not equal the portfolio difference.')}</p>
 <details><summary>{repeat?tr('กฎและเกณฑ์ที่ล็อกไว้','Frozen rules and gates'):tr('กฎห้ากรอบเวลา','Five timeframe rules')}</summary>
 <p>{tr('สัปดาห์และวัน · งดเมื่อราคาปิด BTC ต่ำกว่าค่าเฉลี่ยทั้ง 4 สัปดาห์และ 20 วัน ใช้เฉพาะแท่งที่ปิดแล้ว สัปดาห์เริ่มจันทร์ UTC','Week and day · Skip when BTC closes below both its 4-week and 20-day averages. Closed candles only, weeks start Monday UTC.')}</p>
 {repeat?<p>{tr('คงกฎรายชั่วโมงของ Phase 74 ต้องผ่านทุกข้อ','Retain Phase 74 hourly rules. All criteria required.')} · {['count','days','coverage','halves','dd','stress','cash','edge'].map(k=>label[k]).join(' · ')}</p>:<>
 <p>{tr('4 ชม. · ใช้ราคาปิดสัญญาณต่ำกว่ายอดสูงสุดของ 6 แท่ง 4 ชม. ที่ปิดแล้ว 0.5–5%','4h · Signal close is 0.5–5% below the peak of the last six completed 4h bars.')}</p>
 <p>{tr('1 ชม. · ใช้สัญญาณซื้อช่วงย่อปริมาณสูงเดิมทุกขั้น 15 นาที · ต้องปิดในครึ่งบนของแท่งที่มีช่วงราคา','1h · Original high-volume pullback throughout. 15m · Close in the top half of a non-flat candle.')}</p></>}
 <p>{repeat?tr('สุ่มช่วง 14 วันแบบจับคู่ 20,000 ครั้ง หางล่าง 0.05/28','20,000 paired 14-day draws at 0.05/28.'):tr('กฎออก ขนาด และต้นทุนตาม Phase 74 ช่วงหลักเคยใช้วิจัยแล้ว ขอบล่างใช้ช่วง 14 วันแบบจับคู่ 20,000 รอบ หางล่าง 0.05/28','Phase 74 sizing, exits and costs. Previously studied primary periods. Bounds use 20,000 paired 14-day draws at 0.05/28.')}</p></details></section>
 <section className="panel panel-pad mt-4"><h2>{tr('ตรวจสัญญาณย้อนหลัง','Signal history')} · {lines.length}</h2>
 <div className="meta-nav my-3">{Object.entries(reasons).map(([k,v])=><button key={k} aria-pressed={filter===k} onClick={()=>show(k)}>{v}</button>)}</div>
 <p className="hint">{repeat?tr('แสดงส่วนต่างจากค่าเฉลี่ย BTC และกำไรขาดทุนรายเทรด','BTC distance from averages and per-trade profit or loss'):tr('สัปดาห์และวันแสดงส่วนต่างจากค่าเฉลี่ย 4 ชม. แสดงระยะย่อ 15 นาทีแสดงตำแหน่งปิดจากต่ำสุดถึงสูงสุด','Week and day show distance from averages. 4h shows pullback depth. 15m shows close position from low to high.')}</p>
 <div className="table-scroll max-h-96"><table>{head([tr('เวลา','Time'),tr('เหรียญ','Asset'),tr('ผล','Decision'),'BTC 1W','BTC 1D',...(repeat?[]:['4h','1h',tr('ปริมาณ','Volume'),'15m']),'Phase 74 USDT',repeat?'Phase 76 USDT':'Phase 75 USDT'])}
 <tbody>{lines.map(x=><tr key={x.t+x.symbol}><td>{time(x.t)}</td><td>{x.symbol}</td><td>{reasons[x.why]}</td><td>{gain(x.week)}</td><td>{gain(x.day)}</td>{!repeat&&<><td>{pct(x.dip)}</td><td>{pct(x.hour)}</td><td>{x.volume==null?'—':f(x.volume,2)+'×'}</td><td>{pct(x.position,1)}</td></>}<td>{gain(x.prior,true)}</td><td>{gain(x.result,true)}</td></tr>)}</tbody></table></div>
 </section></main>
}
