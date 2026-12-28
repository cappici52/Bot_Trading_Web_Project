import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Score={n:number;wins:number;net:number;stress:number;gross:number;halves:number[][];cashBound?:number;baseBound?:number}
type Group={pending:number;scores:Record<string,Score>;assets:Record<string,Record<string,Score>>}
type Report={choice:string;passed:boolean;check:Group;periods:Record<string,Group>;plan:{factors:Record<string,string[]>}}

export default function Phase89(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>()
 const [period,select]=useState('check'),[asset,choose]=useState('all'),[factor,focus]=useState('relative')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study89.json',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!data)return <main className="workspace">{data===null?tr('ยังไม่มีรายงาน รัน python -m server.phase89','Report unavailable. Run python -m server.phase89'):'…'}</main>
 const labels:Record<string,string>={
  all:tr('ก่อนกรอง','Unfiltered'),market:tr('ภาวะตลาด','Market'),volatility:tr('ความผันผวน','Volatility'),
  relative:tr('เทียบ BTC','Relative to BTC'),volume:tr('ปริมาณซื้อขาย','Volume'),support:tr('แนวรับ','Support'),resistance:tr('แนวต้าน','Resistance'),
  up:tr('ขาขึ้น','Up'),range:tr('ไซด์เวย์','Range'),down:tr('ขาลง','Down'),volatile:tr('ผันผวนจัด','Volatile'),
  rising:tr('SMA5 สูงกว่า SMA14','SMA5 above SMA14'),other:tr('SMA5 ไม่สูงกว่า SMA14','SMA5 at or below SMA14'),
  stronger:tr('แข็งกว่า BTC','Outperformed BTC'),weaker:tr('ไม่ชนะ BTC','At or below BTC'),benchmark:tr('BTC ตัวอ้างอิง','BTC reference'),
  active:tr('อย่างน้อย 1.5 เท่า','At least 1.5×'),normal:tr('ต่ำกว่า 1.5 เท่า','Below 1.5×'),
  high:'≥ 1%',low:'< 1%',near:'≤ 1 ATR',far:'> 1 ATR',room:'≥ 1 ATR',tight:'< 1 ATR'}
 const label=(key:string)=>key.split('/').map(k=>labels[k]??k).join(' · ')
 const periods:Record<string,string>={check:tr('ตรวจซ้ำ · ต.ค. 23 – มี.ค. 24','Check · Oct 23 – Mar 24'),'2024':tr('เม.ย.–ก.ค. 24','Apr–Jul 24'),extra:tr('ส.ค. 24 – มี.ค. 25','Aug 24 – Mar 25'),'2025':tr('เม.ย.–ก.ค. 25','Apr–Jul 25')}
 const tabs=(keys:string[],names:Record<string,string>,active:string,change:(k:string)=>void)=><div className="meta-nav my-3 flex-wrap">{keys.map(k=><button key={k} aria-pressed={active===k} onClick={()=>change(k)}>{names[k]??k}</button>)}</div>
 const money=(v:number)=><b className={v<0?'h-down':v>0?'h-up':''}>{v>0?'+':''}{f(v,2)}</b>
 const key=data.choice,locked=data.check.scores[key]
 const p=period==='check'?data.check:data.periods[period]
 const scores=asset==='all'?p.scores:p.assets[asset]
 const rows=period==='check'?['all',key]:['all',...data.plan.factors[factor].map(v=>factor+'/'+v)]
 const cols=[tr('เงื่อนไข','Rule'),tr('ชนะ / ปิด','Wins / closed'),tr('อัตราชนะ','Win rate'),tr('ก่อนต้นทุน','Gross'),tr('ต้นทุน','Costs'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','Stress net')]
 const row=(name:string,s:Score)=><tr key={name} className={name===key?'h-selected':''}><td>{label(name)}</td><td>{s.wins} / {s.n}</td>
 {s.n?<><td>{f(100*s.wins/s.n,2)}%</td><td>{money(s.gross)}</td><td>{f(s.gross-s.net,2)}</td><td>{money(s.net)}</td><td>{money(s.stress)}</td></>:<td colSpan={5}>{tr('ไม่มีแผนที่ปิดครบ','No completed plans')}</td>}</tr>
 const eth=p.assets.ETHUSDT.all,sol=p.assets.SOLUSDT.all
 const alt={...eth,n:eth.n+sol.n,wins:eth.wins+sol.wins,gross:eth.gross+sol.gross,net:eth.net+sol.net,stress:eth.stress+sol.stress}
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">89 · {tr('จำลองย้อนหลัง','Historical only')}</span>
 <a className="h-up" href={routes[90]}>{tr('โมเดลประเมินแผน','Plan quality')} ↗</a>
 <a className="h-up" href={routes[88]}>Phase 88 ↗</a><a className="h-up" href={routes[35]}>{tr('แผนเทรด','Planner')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('คัดแผนตามสภาพตลาด','Market filters')}</h1>
 <p>{tr('ใช้จุดเข้าคุ้มต้นทุน Phase 87 และจุดขายเดิม · หน่วย USDT','Phase 87 cost filter and original exits · USDT')}</p></div></div>
 <section className="panel panel-pad">
 <h2 className="gold">{label(key)} · {data.passed?tr('ผ่านเกณฑ์วิจัย','Research checks passed'):tr('ยังไม่ผ่านเกณฑ์','Not validated')}</h2>
 <p>{periods.check} · {tr('ทุกเหรียญ · ล็อกเงื่อนไขก่อนเปิดผลช่วงนี้','All assets · rule locked before checking this window')}</p>
 <div className="grid gap-3 sm:grid-cols-3 my-4">
 <div>{tr('ปิดครบ / ขั้นต่ำ','Closes / minimum')}<div className="text-2xl">{locked.n} / 100</div></div>
 <div>{tr('สุทธิหลังกรอง','Filtered net')}<div className="text-2xl">{money(locked.net)}</div></div>
 <div>{tr('ต่างจากก่อนกรอง','Change vs unfiltered')}<div className="text-2xl">{money(locked.net-data.check.scores.all.net)}</div></div>
 </div>
 <p>{tr('กำไรสุทธิครึ่งแรก / ครึ่งหลัง','Net in first / second half')} {money(locked.halves[0][0])} / {money(locked.halves[1][0])}</p>
 <p>{tr('เมื่อต้นทุนเพิ่ม 50%','At 1.5× costs')} {money(locked.halves[0][1])} / {money(locked.halves[1][1])}</p>
 <p>{tr('ขอบล่างเทียบเงินสด / ไม่กรอง เมื่อต้นทุนสูง','Stressed lower bounds vs cash / unfiltered')} {money(locked.cashBound!)} / {money(locked.baseBound!)}</p>
 <p className="hint">{tr('ต้องกำไรทั้งสองครึ่งช่วงที่ต้นทุนปกติและสูง และขอบล่างทั้งคู่ต้องเป็นบวก ช่วงนี้เก่ากว่าช่วงเลือกกฎ','Both halves must be profitable at both costs and both bounds positive. This check predates rule selection windows.')}</p>
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('เปรียบเทียบเงื่อนไข','Compare filters')}</h2>
 {tabs(['check','2024','extra','2025'],periods,period,select)}
 {tabs(['all',...Object.keys(p.assets)],{all:tr('ทุกเหรียญ','All assets'),BTCUSDT:'BTC',ETHUSDT:'ETH',SOLUSDT:'SOL'},asset,choose)}
 {period==='check'?<p>{tr('ช่วงตรวจซ้ำแสดงเฉพาะกฎที่ล็อกและตัวเทียบ เลือกช่วงอื่นเพื่อดูปัจจัยทั้งหมด','Only the locked filter and controls appear here. Select another window for all factors.')}</p>:tabs(Object.keys(data.plan.factors),labels,factor,focus)}
 <div className="table-scroll"><table><thead><tr>{cols.map(v=><th key={v}>{v}</th>)}</tr></thead><tbody>
 {rows.map(k=>row(k,scores[k]))}
 {asset==='all'&&(period==='check'||factor==='relative')&&row(tr('งด BTC อย่างเดียว','Exclude BTC only'),alt)}
 </tbody></table></div>
 <p className="hint">{tr('แผนค้างทุกเหรียญที่ไม่นำมาคิด','Unfinished across all assets')} {p.pending} · {tr('BTC เป็นตัวอ้างอิง จึงไม่เข้าเกณฑ์แข็งกว่า BTC ใช้แถวงด BTC ตรวจผลจากการตัดเหรียญนี้ออก','BTC is the benchmark and cannot outperform itself. Excluding BTC alone isolates that effect.')}</p>
 <details><summary>{tr('เกณฑ์และข้อจำกัด','Definitions and limitations')}</summary>
 <p>{tr('ใช้แท่งปิดก่อนสร้างแผน เทียบผลตอบแทน 24 ชั่วโมงกับ BTC ความผันผวนวัดจากส่วนเบี่ยงเบนมาตรฐานผลตอบแทนรายชั่วโมง 24 แท่ง ปริมาณชั่วโมงล่าสุดเทียบมัธยฐาน 24 ชั่วโมงก่อนหน้า ระยะจากราคาเข้าถึงแนวรับและแนวต้านวัดเป็น ATR','Closed bars at creation. Compare 24h returns with BTC, sample deviation of 24 hourly returns, last hourly volume versus the prior 24h median and distances from entry in ATR.')}</p>
 <p>{tr('เลือกกฎเดียวที่เพิ่มผลสุทธิเมื่อต้นทุนสูงได้ดีที่สุดในช่วงที่แย่ที่สุด ต้องเก็บอย่างน้อย 10 แผนและตัดอย่างน้อยหนึ่งแผนทุกช่วงพัฒนา สุ่มจับคู่ตามวันเข้าเป็นช่วง 30 วัน 20,000 ครั้ง','Select one rule by worst-window stressed improvement, keeping ≥10 and skipping ≥1 per development window. 20,000 paired 30-day draws by entry day.')}</p>
 <p>{tr('บางภาวะถูกตัดออกตั้งแต่ก่อนเข้า แผนอาจซ้อนกัน ไม่มีพอร์ตร่วม ข่าวและราคาเสนอซื้อขายย้อนหลังไม่ครบ ไม่มีการแก้แผนสด','Some states were already blocked. Plans may overlap without shared capital. Quote and news history incomplete. No live changes.')}</p>
 </details></section></main>
}
