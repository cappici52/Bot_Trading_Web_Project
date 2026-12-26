import {useEffect,useState} from 'react'
import {Activity} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Service={phase:number;online:boolean;stale?:boolean;last?:number;days?:number;gaps?:number;coverage?:number;start?:number;end?:number;release?:number}
type Health={at:number;services:Service[];system:{cpu:number;gpu:number|null;ram:number;free:number;total:number;rss:number}}
type Row={phase:number;source:string;label:string;net:number|null;dd:number|null;kind:string;n:number|null}
type Group={label:string;n:number;wins:number;avg:number}
type Analysis={n?:number;dates:number;time:number;costs:number;regime:Group[];votes:Group[];signals?:{name:string;dev:number;held:number}[]
 costAudit?:{erased:number;flips:number};states?:Record<string,Record<string,{net:number;hours:number}>>}
type Result={total:number;stress:number;dd:number;lower?:number;weeks?:number;curve:number[];checks?:Record<string,boolean>}
type Period={start:number;end:number;n:number;rows:Record<string,Result>}
type Center={at:number;issues:string[];rows:Row[];analysis?:Analysis;study?:{passed:string[];dev:Record<string,Period>;early:Record<string,Period>}}

function useReport<T>(path:string,ms:number){
 const [data,set]=useState<T>()
 const [failed,fail]=useState(false)
 useEffect(()=>{
   const c=new AbortController()
   let id=0
   async function load(){
     try{
       const r=await fetch(path,{cache:'no-store',signal:c.signal})
       if(!r.ok)throw Error()
       const d=await r.json()
       if(!c.signal.aborted){set(d);fail(false)}
     }catch{if(!c.signal.aborted){set(undefined);fail(true)}}
     if(!c.signal.aborted)id=window.setTimeout(load,ms)
   }
   void load()
   return ()=>{c.abort();clearTimeout(id)}
 },[path,ms])
 return {data,failed}
}

export default function Lab28(){
 const {language,setLanguage,t,format,timestamp}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const {data:h,failed:offline}=useReport<Health>('/api/status',30000)
 const {data:d,failed}=useReport<Center>('/api/center',300000)
 const [tab,open]=useState(0),[asset,choose]=useState('BTCUSDT'),[rule,pick]=useState('trend')
 const [phase,filter]=useState(''),[search,find]=useState(''),[kind,unit]=useState('')
 const a=d?.analysis,b=d?.study,s=h?.system
 const pct=(n?:number|null)=>n==null?'—':format(100*n)+'%'
 const date=(n?:number)=>n?new Date(n).toISOString().slice(0,10):'—'
 const tone=(n:number|null)=>!n?'':n>0?'h-up':'h-down'
 const heads=(cols:string[])=><thead><tr>{cols.map(c=><th key={c}>{c}</th>)}</tr></thead>
 const metric=(k:string,v:string,color='')=><div key={k}><dt>{k}</dt><dd className={color}>{v}</dd></div>
 const tabs=[tr('สถานะระบบ','System'),tr('ทดสอบ BTC และ ETH','BTC & ETH tests'),tr('วิเคราะห์สัญญาณ','Signal audit'),tr('คลังผลทดลอง','Study catalog')]
 const names:Record<string,string>={trend:tr('ตามแนวโน้ม','Trend'),hold:tr('ซื้อถือ','Hold'),cash:tr('เงินสด','Cash'),pause:tr('พักเมื่อผันผวน','Pause'),switch:tr('สลับกลยุทธ์','Switch'),
 up:tr('ขึ้น','Up'),down:tr('ลง','Down'),range:tr('ออกข้าง','Range'),strong:tr('ขึ้นแรง','Strong'),crash:tr('ร่วงแรง','Crash'),unknown:tr('ไม่ทราบ','Unknown'),
 strength:tr('แรงส่ง','Momentum'),flow:tr('แรงซื้อ','Buy flow')}
 const labels:Record<string,string>={total:tr('ผลสะสม','Cumulative'),mean:tr('เฉลี่ยต่อสัญญาณ','Mean per signal'),records:tr('จำนวนบันทึก','Record count'),usdt:tr('มูลค่าล่าสุด USDT','Last value USDT'),paper:tr('พอร์ตจำลองล่าสุด','Last paper return')}
 const gates:Record<string,string>={net:tr('สุทธิบวก','Positive'),stress:tr('ต้นทุนสูงยังบวก','Stress positive'),beat:tr('ชนะซื้อถือ','Beats hold'),dd:tr('ลด DD ≥ 30%','DD reduction ≥ 30%'),interval:tr('ขอบล่างบวก','Lower bound positive')}
 const svc=(p:number)=>p?'Phase '+p:'Shadow'
 const alerts=h?.services.filter(r=>!r.online||r.stale)??[]
 const rows=d?.rows.filter(r=>(!phase||r.phase===Number(phase))&&(!kind||r.kind===kind)&&(r.label+' '+r.source).toLowerCase().includes(search.trim().toLowerCase()))??[]
 const title=tr('ข้อมูลไม่พร้อม ตรวจ data/phase28/service.log','Unavailable. Check data/phase28/service.log')
 const groups=(label:string,g:Group[])=><div className="table-scroll"><table>{heads([label,'N',tr('ชนะ','Win rate'),tr('เฉลี่ยสุทธิ','Mean net')])}<tbody>
 {g.map(v=><tr key={v.label}><td>{names[v.label]??v.label}</td><td>{v.n}</td><td>{pct(v.wins/v.n)}</td><td className={tone(v.avg)}>{pct(v.avg)}</td></tr>)}</tbody></table></div>
 function period(label:string,p:Period){
   const x=p.rows[rule],hold=p.rows.hold
   const max=Math.max(...x.curve,...hold.curve)
   const line=(r:Result)=>r.curve.map((v,i)=>[i*500/p.n,138-130*v/max].join(',')).join(' ')
   return <section className="panel panel-pad"><h2>{label}</h2>
     <p className="hint">{date(p.start)} – {date(p.end)} UTC</p>
     <div className="desk-row"><strong className="h-up">━ {names[rule]} {pct(x.total)}</strong><strong className="gold">━ {names.hold} {pct(hold.total)}</strong></div>
     <svg role="img" aria-label={label} viewBox="0 0 500 145" width="100%" height="145" preserveAspectRatio="none">
      <line x1="0" x2="500" y1={138-130/max} y2={138-130/max} stroke="#607289" strokeDasharray="4 4"/>
      {[hold,x].map((r,i)=><polyline key={i} fill="none" stroke={i?'#52dfbd':'#ffbf57'} vectorEffect="non-scaling-stroke" strokeWidth="2" points={line(r)}/>)}
     </svg>
     <div className="table-scroll"><table>{heads([tr('วิธี','Method'),tr('สุทธิ','Net'),'Max DD',tr('ต้นทุนสูง','Stress')])}<tbody>
     {Object.entries(p.rows).map(([k,r])=><tr key={k} className={k===rule?'h-selected':''}><td>{names[k]}</td><td className={tone(r.total)}>{pct(r.total)}</td><td>{pct(r.dd)}</td><td>{pct(r.stress)}</td></tr>)}</tbody></table></div>
     <div className="desk-row">{Object.entries(x.checks??{}).map(([k,v])=><span key={k} className={v?'h-up':'h-down'}>{v?'✓':'✕'} {gates[k]}</span>)}</div>
     <p className="hint">{tr('ลงทุน','Invested')} {x.weeks}/{p.n} {tr('สัปดาห์ · ขอบล่างส่วนเกินรายสัปดาห์หลังปรับ','weeks · Adjusted weekly excess floor')} {pct(x.lower)}</p>
   </section>
 }
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><Activity className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 28</span>
 <a href="http://127.0.0.1:8791/?news34">{t('Phase 34 · News')} ↗</a>
 <a href="http://127.0.0.1:8791/?scalp33">Phase 33 · Scalping ↗</a>
 <a href="http://127.0.0.1:8791/?day32">Phase 32 · Day Trading ↗</a>
 <a href="http://127.0.0.1:8791/?swing31">Phase 31 · Swing Trading ↗</a>
 <a href="http://127.0.0.1:8798/">{t('Phase 35 · Trading planner')} ↗</a>
 <a href="http://127.0.0.1:8793/">{t('Phase 30 · Live paper lab')} ↗</a>
 <a href="http://127.0.0.1:8792/">{t('Phase 29 · BTC exposure')} ↗</a>
 <a href="http://127.0.0.1:8790/">{t('Phase 27 · Portfolio rotation')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{t('Phase 28 · Research center')}</h1><p>{tr('อ่านอย่างเดียว · ไม่มีการส่งคำสั่ง','Read-only · No orders')}</p></div>
 <span className="hint">{h&&timestamp(h.at)}</span></div>
 <nav className="meta-nav">{tabs.map((v,i)=><button key={i} aria-pressed={tab===i} onClick={()=>open(i)}>{v}</button>)}</nav>
 {(offline||failed)&&<p className="gold" role="alert">{title}</p>}
 {alerts.length>0&&<p role="alert" className="gold">{tr('ตรวจบริการหรือข้อมูลล่าช้า','Check service or stale observations')} · {alerts.map(v=>svc(v.phase)).join(', ')}</p>}
 {!!d?.issues.length&&<details className="gold"><summary>{tr('รายงานที่ไม่พร้อม','Unavailable reports')} · {d.issues.length}</summary>{d.issues.join(', ')}</details>}
 {!tab&&h&&s&&<>
 <section className="panel panel-pad"><h2>{tr('ทรัพยากรทั้งเครื่อง','Host resources')}</h2>
 <dl className="hz-list">{metric('CPU',format(s.cpu,1)+'%')}{metric('GPU',s.gpu==null?'—':s.gpu+'%')}{metric('RAM',format(s.ram,1)+'%')}
 {metric(tr('พื้นที่ว่าง','Free disk'),format(s.free/2**30,1)+' / '+format(s.total/2**30,1)+' GiB',s.free<2**30?'gold':'')}
 {metric(tr('RAM ศูนย์วิจัย','Center RAM'),format(s.rss/2**20,1)+' MiB')}{metric(tr('บริการตอบสนอง','Responding'),h.services.filter(v=>v.online).length+' / '+h.services.length)}</dl>
 {s.free<2**30&&<p role="alert" className="gold">{tr('พื้นที่ว่างต่ำกว่า 1 GiB','Less than 1 GiB free')}</p>}
 </section>
 <section className="panel panel-pad"><h2>{tr('การเก็บข้อมูลและกำหนดเปิดผล','Collection and release schedule')}</h2>
 <div className="table-scroll"><table>{heads([tr('บริการ','Service'),tr('สถานะ','Status'),tr('บันทึกล่าสุด','Last observation'),tr('วันที่มีข้อมูล','Days seen'),tr('ครบ','Coverage'),tr('นาทีขาด','Missing min'),tr('เริ่ม','Start'),tr('สิ้นสุด','End'),tr('เปิดผล','Release')])}
 <tbody>{h.services.map(v=><tr key={v.phase}><td>{v.phase?<a className="h-up" href={'http://127.0.0.1:'+(8763+v.phase)+'/'+(v.phase===15?'#phase15':'')}>{svc(v.phase)} ↗</a>:'Shadow'}</td>
 <td className={!v.online?'h-down':v.stale?'gold':'h-up'}>{!v.online?tr('ไม่ตอบสนอง','Offline'):v.stale?tr('ข้อมูลล่าช้า','Stale'):tr('ตอบสนอง','Responding')}</td>
 <td>{v.last?timestamp(v.last):'—'}</td><td>{v.days??'—'}</td><td className={(v.gaps??0)>0?'gold':''}>{pct(v.coverage)}</td><td>{v.gaps??'—'}</td><td>{date(v.start)}</td><td>{date(v.end)}</td><td>{date(v.release)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ตรวจหน้าเว็บทุก 30 วินาทีเมื่อเปิดหน้านี้ Shadow ดูจากบันทึกสถานะ ความครบถ้วนนับนาทีที่มีบันทึกพอร์ตสด ไม่รวมข้อมูลที่กู้ย้อนหลัง วันที่กำหนดการใช้ UTC เครื่องหมาย — คือไม่มีข้อมูลหรือไม่เกี่ยวข้อง','Web response checked every 30 seconds while open. Shadow uses its heartbeat. Coverage counts recorded portfolio minutes and excludes backfills. Schedule dates are UTC. A dash means unavailable or inapplicable.')}</p>
 </section></>}
 {tab===1&&b&&<>
 <div className="desk-row"><nav className="meta-nav">{['BTCUSDT','ETHUSDT'].map(k=><button key={k} aria-pressed={k===asset} onClick={()=>choose(k)}>{k}</button>)}</nav>
 <nav className="meta-nav">{['trend','pause','switch'].map(k=><button key={k} aria-pressed={k===rule} onClick={()=>pick(k)}>{names[k]}</button>)}</nav>
 <span className="ms-auto gold">BTC · {tr('ผ่านทั้งคู่','Pass both')} {b.passed.length} / 3</span></div>
 <div className="meta-pair">{period(tr('ช่วงพัฒนา','Development'),b.dev[asset])}{period(tr('ช่วงเก่าที่กันไว้','Earlier holdout'),b.early[asset])}</div>
 <p className="hint">{tr('ใช้ข้อมูลปิดวันเสาร์ ปรับทุกวันจันทร์ ต้นทุนต่อฝั่ง 0.15% และ 0.225% เมื่อเพิ่มต้นทุน เส้นประคือทุนเริ่มต้น ETH เป็นตัวเปรียบเทียบหนึ่งเหรียญ ผลย้อนหลังไม่รับประกันกำไร','Saturday information, Monday rebalance. Per-side costs of 0.15% and 0.225%. Dashed line marks starting capital. ETH is a single control. Historical results do not guarantee returns.')}</p></>}
 {tab===2&&a&&<>
 {a.n&&<section className="panel panel-pad"><h2>Phase 25 · {tr('วิเคราะห์รายการซ้ำ','Trade replay')}</h2><dl className="hz-list">
 {metric(tr('สัญญาณ','Signals'),format(a.n,0))}{metric(tr('เวลาเข้าที่ต่างกัน','Distinct entries'),format(a.dates,0))}{metric(tr('เวลาสิ้นสุดผิด','Invalid end times'),String(a.time))}{metric(tr('ต้นทุนผิดสูตร','Cost mismatches'),String(a.costs))}{metric(tr('กำไรหายหลังต้นทุน','Gains erased'),String(a.costAudit?.erased??'—'))}</dl>
 <div className="meta-pair">{groups(tr('สภาวะ','Regime'),a.regime)}{groups(tr('กรอบเวลาบวก','Positive frames'),a.votes)}</div>
 <p className="hint">{tr('หลายกลยุทธ์อาจนับเหตุการณ์เดียวกัน ผลเฉลี่ยเป็นข้อมูลเชิงพรรณนา ไม่ควรรวมเป็นผลตอบแทนพอร์ต','Events overlap across strategies. Means are descriptive and cannot be summed as portfolio returns.')}</p></section>}
 {a.signals&&<section className="panel panel-pad"><h2>Phase 27 · Spearman</h2><div className="table-scroll"><table>{heads([tr('สัญญาณ','Signal'),tr('พัฒนา','Development'),tr('คู่ใหม่','Unseen')])}<tbody>{a.signals.map(v=><tr key={v.name}><td>{names[v.name]}</td><td>{format(v.dev,4)}</td><td>{format(v.held,4)}</td></tr>)}</tbody></table></div></section>}
 {a.states&&<section className="panel panel-pad"><h2>Phase 23 · {tr('ผลตามสภาวะตลาดในชุดพัฒนา','Development returns by market regime')}</h2>
 <div className="table-scroll"><table>{heads([tr('วิธี','Method'),...Object.keys(a.states.hold).map(k=>names[k]??k)])}<tbody>{Object.entries(a.states).map(([k,v])=><tr key={k}><td>{names[k]??k}</td>{Object.keys(a.states!.hold).map(j=><td key={j} className={tone(v[j]?.net)}>{pct(v[j]?.net)}</td>)}</tr>)}</tbody></table></div></section>}
 </>}
 {tab===3&&d&&<section className="panel panel-pad"><div className="desk-row">
 <select className="bg-slate-900" aria-label="Phase" value={phase} onChange={e=>filter(e.target.value)}><option value="">{tr('ทุกเฟส','All phases')}</option>{[...Array.from({length:27},(_,i)=>i),29].map(i=><option key={i} value={i+1}>Phase {i+1}</option>)}</select>
 <select className="bg-slate-900" aria-label={tr('หน่วย','Units')} value={kind} onChange={e=>unit(e.target.value)}><option value="">{tr('ทุกหน่วย','All units')}</option>{Object.entries(labels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select>
 <input className="border rounded px-2 py-1 max-w-full" aria-label={tr('ค้นหา','Search')} placeholder={tr('ชื่อหรือไฟล์','Name or source')} value={search} onChange={e=>find(e.target.value)}/>
 <span className="hint">{rows.length} / {d.rows.length} · {timestamp(d.at)}</span></div>
 <p className="hint">{tr('ข้อมูลต่างช่วงเวลาและหน่วย เฟสแรกจัดกลุ่มตามประเภทข้อมูล N อาจเป็นจำนวนเทรด รอบ หรือบันทึกตามรายงานต้นทาง','Different periods and units. Early phases are grouped by data type. N counts trades, periods or observations depending on source.')}</p>
 <div className="table-scroll" style={{maxHeight:'60vh',overflow:'auto'}}><table>{heads(['Phase',tr('รายการ','Label'),tr('หน่วย','Unit'),tr('ผล','Value'),'DD','N',tr('แหล่งข้อมูล','Source')])}<tbody>{rows.map((r,i)=><tr key={i}><td>{r.phase}</td><td>{r.label}</td><td>{labels[r.kind]}</td><td className={tone(r.net)}>{r.kind==='usdt'?format(r.net):pct(r.net)}</td><td>{pct(r.dd)}</td><td>{r.n??'—'}</td><td>{r.source}</td></tr>)}</tbody></table></div></section>}
 {((tab===0&&!h&&!offline)||(tab!==0&&!d&&!failed))&&<p>{tr('กำลังอ่านข้อมูลในเครื่อง','Reading local records')}</p>}
 </main>
}
