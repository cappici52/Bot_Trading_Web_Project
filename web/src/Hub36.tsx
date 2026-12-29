import {useEffect,useRef,useState} from 'react'
import {Activity,ArrowUpRight,ChartCandlestick,Layers3,LayoutDashboard,Menu,Search,X} from 'lucide-react'
import {useLocale} from './locale'
import {destination,hub,routes} from './navigation36'
import './hub36.css'

type Account={role:string;currency:string;equity:number|null;profit:number|null;percent:number|null;fee:number|null;friction:number|null;rank?:number}
type Group={rows:Account[];status:string|null;started?:number|string;end?:number;nextSlot?:number}
type Planner={scans:Record<string,{score:number;style:string;action:string}>;queue:number;news:string;paused:boolean}
type Summary={at:number;groups:Record<string,Group|null>&{plans:Planner|null}}
type Service={phase:number;online:boolean;stale?:boolean;coverage?:number;last?:number;gaps?:number;start?:number;end?:number;release?:number}
type Health={at:number;services:Service[]}
const sections=[['home','92','98','97','96','95','94','93','68','91','90','89','88','87','86','85','84','83','82','81','80','79','78','77','76','75','74','73','72','71','69','70','67','desk','35','37','38','39','40','41','42','43','44','45','46','47','48','49','50','51','52','53','54','55','56','57','58','59','60','62','63','64','65','66','portfolio','34','services'],['15','16','30','league','shadow','28'],['31','32','33','29','27','26','25','24','23','22','21','20','19','18','17','research','settings']]
const accountGroups:Record<string,string>={study:'15',styles:'16',lab:'30',league:'league',shadow:'shadow',desk:'portfolio'}
function useRead<T>(url:string,interval:number,enabled:boolean){
 const [state,set]=useState<T|null>()
 useEffect(()=>{
  if(!enabled){set(undefined);return}
  const c=new AbortController()
  let id=0
  async function read(){
   try{
    const r=await fetch(url,{cache:'no-store',signal:AbortSignal.any([c.signal,AbortSignal.timeout(9000)])})
    if(!r.ok)throw Error()
    const x=await r.json()
    if(!c.signal.aborted)set(x)
   }catch{if(!c.signal.aborted)set(null)}
   if(!c.signal.aborted)id=window.setTimeout(read,interval)
  }
  void read()
  return ()=>{c.abort();clearTimeout(id)}
 },[url,interval,enabled])
 return state
}
function current(){
 const key=location.hash.slice(1)
 return key==='services'||(Object.hasOwn(routes,key)&&Number(key)>=16)?key:'home'
}
export default function Hub36(){
 const {language,setLanguage,timestamp,format:f}=useLocale()
 function time(value:number|string){
  const ms=typeof value==='string'?Date.parse(value):value
  return Number.isFinite(ms)?timestamp(ms):'—'
 }
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [key,change]=useState(current),[menu,toggle]=useState(false),[search,find]=useState('')
 useEffect(()=>{
  if(!menu)return
  const close=(event:KeyboardEvent)=>{if(event.key==='Escape')toggle(false)}
  window.addEventListener('keydown',close)
  return ()=>window.removeEventListener('keydown',close)
 },[menu])
 const [group,choose]=useState('study'),[reload,refresh]=useState(0)
 const frame=useRef<HTMLIFrameElement>(null)
 const health=useRead<Health>('/api/status',30000,true)
 const data=useRead<Summary>('/api/overview',5500,key==='home')
 const labels:Record<string,string>={
 home:tr('ภาพรวม','Overview'),desk:tr('ตลาดสด','Live desk'),portfolio:tr('พอร์ตหลัก','Main portfolio'),
 services:tr('สถานะระบบ','System health'),league:tr('ลีกกลยุทธ์','Strategy league'),shadow:tr('ทดลองเงา','Shadow study'),
 research:tr('ทดสอบย้อนหลัง','Backtesting'),settings:tr('ตั้งค่าพอร์ตหลัก','Desk settings'),
 15:tr('การทดลอง 90 วัน','90-day study'),16:tr('พอร์ต 6 รูปแบบ','Six trading styles'),
 17:tr('วิจัยโมเดล','Model research'),18:tr('ทดสอบกลยุทธ์','Strategy lab'),19:tr('วิเคราะห์การเทรด','Trade diagnostics'),
 20:tr('ต้นทุนซื้อขาย','Trading costs'),21:tr('เปรียบเทียบกลยุทธ์','Strategy comparison'),22:tr('วิจัยพอร์ต','Portfolio lab'),
 23:tr('จัดสรรตามตลาด','Adaptive allocation'),24:tr('สแกนตลาด','Market scanner'),25:tr('ทดสอบกฎ','Rule tests'),
 26:tr('ความเสถียร','Robustness'),27:tr('หมุนเวียนสินทรัพย์','Asset rotation'),28:tr('ศูนย์วิจัย','Research center'),
 29:tr('สัดส่วน BTC','BTC exposure'),30:tr('พอร์ตจำลองสด 12 ชุด','12 live paper accounts'),31:'Swing Trading',
 98:tr('แข่ง 4 พอร์ตสด','Paper competition'),97:tr('ทดสอบตลาดต่างช่วง','Earlier market tests'),96:tr('สลับตามตลาด','Regime routing'),95:tr('เทียบกลยุทธ์','Strategy comparison'),94:tr('ย้อนดูผลงานกลยุทธ์','Strategy archive'),93:tr('ทดสอบจุดเข้าออก','Entry & exit tests'),92:tr('แผนวันนี้','Daily plans'),91:tr('กู้ผลแผนขาดช่วง','Plan recovery'),90:tr('โมเดลประเมินแผน','Plan quality'),89:tr('คัดแผนตามตลาด','Market filters'),88:tr('เทียบจุดขาย','Exit comparison'),87:tr('เทียบจุดเข้าซื้อ','Entry comparison'),86:tr('ตรวจสูตรแผนเทรด','Planner replay'),85:tr('\u0e04\u0e31\u0e14\u0e40\u0e2b\u0e23\u0e35\u0e22\u0e0d vs \u0e15\u0e30\u0e01\u0e23\u0e49\u0e32','Selection vs basket'),84:tr('ความเสี่ยงและที่มาของผลตอบแทน','Risk and attribution'),83:tr('เทียบวิธีลงทุน','Benchmarks'),82:tr('ต้นทุนรายเทรด','Cost breakdown'),81:tr('ทดสอบข้ามเหรียญ','Unseen assets'),80:tr('ฝึกใหม่รายเดือน','Monthly refit'),79:tr('สัญญาณก่อนกำไรก้อนใหญ่','Large winner signals'),78:tr('ทดสอบวิธีรักษากำไร','Profit protection'),77:tr('คุณภาพจุดเข้าและออก','Entry and exit timing'),76:tr('ตรวจซ้ำสัปดาห์และวัน','Week and day replication'),75:tr('กรองหลายกรอบเวลา','Multi-timeframe filters'),74:tr('กลยุทธ์ปรับตามตลาด','Adaptive portfolio'),73:tr('พอร์ตสวิง 7 วัน','Seven-day swing portfolio'),72:tr('ระยะเวลาถือ','Holding periods'),71:tr('แรงซื้อและพฤติกรรมราคา','Order flow and price patterns'),70:tr('ทดสอบจุดเข้าและออก','Entry and exit tests'),69:tr('ตรวจแผนที่ไม่ได้เข้า','Skipped plan audit'),68:tr('ผู้ช่วยและผลรายเหรียญ','Decision desk by asset'),67:tr('ผู้ช่วยตัดสินใจ','Decision desk'),66:tr('ลดความเสี่ยงพอร์ต','Portfolio risk controls'),65:tr('พอร์ตตามแรงส่ง','Momentum portfolios'),64:tr('กรองสภาพตลาด','Regime filters'),63:tr('จุดขาย 4 ชั่วโมง','4h exits'),62:tr('เทียบกลยุทธ์ 5 กรอบ','Five-interval study'),60:tr('5 พอร์ตทดลองสด','Five forward portfolios'),59:tr('ML กรองสัญญาณรายสัปดาห์','Weekly ML'),58:tr('เจาะลึกการฟื้นตัว','Reversion analysis'),57:tr('กลยุทธ์ตามสภาพตลาด','BTC regimes'),56:tr('เทียบ 6 กลยุทธ์','Six strategies'),55:tr('โมเดล 48 เหรียญ','48-asset study'),54:tr('คัดกรองด้วย ML','ML screening'),53:tr('ซื้อกลับหลังขาย','Re-entry study'),52:tr('ความเสถียรของกำไร','Return stability'),51:tr('ทดสอบข้ามเหรียญ','Cross-asset tests'),50:tr('ปรับสัดส่วน BTC','Dynamic BTC'),49:tr('พอร์ตผสม BTC','BTC allocations'),48:tr('เปรียบเทียบจุดขาย BTC','BTC exit rules'),47:tr('ถือตามแนวโน้ม','Holding periods'),46:tr('เข้าเทรดหรือถือเงินสด','Trade or cash'),45:tr('ข้อมูลตลาด','Market intelligence'),44:tr('ตรวจสอบระบบ','System audit'),43:tr('BTC หรือ Altcoin','BTC or altcoins'),42:tr('ทดสอบข้ามตลาด','Transfer tests'),41:tr('คัดเหรียญเทียบ BTC','Rotation vs BTC'),40:tr('ทดสอบจุดขาย','Exit comparison'),39:tr('ถือเหรียญหรือเงินสด','Crypto vs cash'),38:tr('แข่งกับ Freqtrade','Freqtrade comparison'),37:tr('ผลทดลองตลาดสด','Forward testing'),32:'Day Trading',33:'Scalping',34:tr('ข่าวและตลาด','News and markets'),35:tr('แผนเทรด','Trading planner'),
 active:tr('เชิงรุก','Active'),passive:tr('ซื้อแล้วถือ','Buy and hold'),original:tr('กฎเดิม','Original'),
 candidate:tr('กฎทดลอง','Candidate'),higher_costs:tr('ต้นทุนสูง','Higher costs'),day:tr('ภายในวัน','Day'),
 swing:tr('สวิง','Swing'),position:tr('ระยะยาว','Position'),HOLD:tr('รอก่อน','Hold'),WAIT_CONFIRM:tr('รอยืนยัน','Wait for confirmation'),
 paused:tr('พักอยู่','Paused'),running:tr('ทำงาน','Running'),complete:tr('ครบกำหนด','Complete'),waiting:tr('รอราคาสด','Waiting for quotes'),
 quiet:tr('ไม่มีข่าวใหม่ที่รับทันใน 1 ชม.','No timely headlines in 1h'),recent:tr('พบข่าวใหม่','Recent headline'),missing:tr('ข้อมูลข่าวไม่ครบ','Incomplete news coverage')}
 const titles=[tr('ใช้งานประจำ','Workspace'),tr('ติดตามผล','Studies'),tr('เครื่องมือวิจัย','Research tools')]
 const offline=tr('ไม่พร้อมใช้งาน','Unavailable')
 const link=(id:string)=>destination(id,language)
 const services=health?.services??[]
 const alerts=services.filter(v=>!v.online||v.stale)
 const plan=data?.groups.plans,book=data?.groups[group]
 const study=services.find(s=>s.phase===15)
 const progress=study?.start&&study.end&&health?Math.min(100,Math.max(0,100*(health.at-study.start)/(study.end-study.start))):null
 const phase=Number(key)
 const service=services.find(v=>v.phase===phase)
 const embedded=phase>=16
 const src=routes[key]
 const matches=(id:string)=>(labels[id]+' '+id).toLowerCase().includes(search.toLowerCase().trim())
 const percent=(n?:number|null)=>n==null?'—':f(n)+'%'
 function sync(){
   if(src)frame.current?.contentWindow?.postMessage({paperLanguage:language},new URL(src).origin)
 }
 useEffect(()=>{
  const update=()=>{change(current());toggle(false);find('');window.scrollTo(0,0)}
  window.addEventListener('hashchange',update)
  return ()=>window.removeEventListener('hashchange',update)
 },[])
 useEffect(()=>{
   if(!embedded)return
   sync()
   const relay=(e:MessageEvent)=>{
    if(e.origin!==new URL(src).origin||e.source!==frame.current?.contentWindow)return
    if(e.data?.paperReady===true)sync()
    const pref=e.data?.paperPrefer
    if(pref==='en'||pref==='th')setLanguage(pref)
    const next=e.data?.paperNavigation
    if(typeof next==='string'&&Object.hasOwn(routes,next))location.assign(destination(next,language))
   }
   window.addEventListener('message',relay)
   return ()=>window.removeEventListener('message',relay)
 },[src,language,embedded,setLanguage])
 const count=services.filter(s=>s.online).length
 const navIcons:Record<string,typeof Activity>={home:LayoutDashboard,desk:ChartCandlestick,services:Activity,portfolio:Layers3}
 return <div className="hub36">
 <header className="top36">
 <button className="hamburger36" onClick={()=>toggle(!menu)} aria-label={tr('เมนู','Menu')} aria-expanded={menu}>{menu?<X/>:<Menu/>}</button>
 <a className="brand36" href={hub}><Activity size={21}/> Paper Desk</a>
 <a className="pos36" href={link('desk')}>{tr('กราฟและแผนเทรด','Chart & plans')}</a>
 <strong>{labels[key]}</strong>
 <span className="badge36">{tr('เงินจำลองเท่านั้น','Paper only')}</span>
 <button className="lang36" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <nav className={'rail36 '+(menu?'open36':'')} aria-label={tr('เมนูรวม','All pages')}>
 <label><Search size={15}/><input value={search} onChange={e=>find(e.target.value)} placeholder={tr('ค้นหาชื่อหรือเลขเฟส','Find a page or phase')}/></label>
 {sections.map((items,i)=>items.some(matches)&&<div key={i}><h3>{titles[i]}</h3>{items.filter(matches).map(id=>{
  const Icon=navIcons[id]
  return <a key={id} href={link(id)} aria-current={key===id?'page':undefined} onClick={()=>toggle(false)}>
   {Icon?<Icon size={16}/>:<small>{Number(id)||'·'}</small>} {labels[id]}</a>
 })}</div>)}
 {!sections.flat().some(matches)&&<p>{tr('ไม่พบหน้า','No pages found')}</p>}</nav>
 {menu&&<button className="shade36" aria-label={tr('ปิดเมนู','Close menu')} onClick={()=>toggle(false)}/>}
 <main className={'body36 '+(embedded?'embed36':'')}>
 {embedded?service?.online===false?<div className="empty36"><h2>{labels[key]} · {offline}</h2>
 <p>{tr('ตรวจว่าเปิดบริการนี้ในเครื่องแล้ว','Check that the local service is running.')}</p>
 <a href={link('services')}>{labels.services} →</a></div>:
 <><iframe key={key+':'+reload} ref={frame} title={labels[key]} src={src} onLoad={sync} referrerPolicy="no-referrer"/>
 <button className="refresh36" onClick={()=>refresh(reload+1)}>{tr('โหลดหน้าใหม่','Reload panel')}</button></>:
 <div className="content36">
 <div className="line36"><h1>{key==='home'?tr('ภาพรวมการทดลอง','Study overview'):labels.services}</h1>
 <small>{key==='home'&&data?time(data.at):health?time(health.at):'…'}</small></div>
 {(health===null||data===null)&&<p className="warn36" role="alert">{tr('ดึงข้อมูลบางส่วนไม่ได้ ระบบจะลองใหม่อัตโนมัติ','Some data is unavailable. Retrying automatically.')}</p>}
 {alerts.length>0&&<a className="warn36" href={link('services')}>{tr('บริการหยุดหรือข้อมูลล่าช้า','Offline or stale')} · {alerts.map(s=>s.phase||'Shadow').join(', ')} →</a>}
 {key==='home'?<>
 <div className="tiles36">
 {[[tr('บริการที่ตอบสนอง','Responding services'),health?count+' / '+services.length:'—','services'],
 [tr('สแกนคริปโต','Crypto scans'),plan?Object.keys(plan.scans).length+' / 3':'—','35'],
 [tr('คิววิจัย','Research queue'),plan?String(plan.queue):'—','35'],
 [tr('ข้อมูลครบ · 90 วัน','90-day coverage'),study?.coverage!=null?percent(study.coverage*100):'—','15']].map(([name,v,id])=>
 <a key={name} className="card36" href={link(id)}><span>{name}</span><strong>{v}</strong><ArrowUpRight size={16}/></a>)}</div>
 <div className="columns36">
 <section className="card36"><div className="line36"><h2>{labels[35]}</h2><a href={link('35')}>{tr('เปิดกราฟ','Open charts')} →</a></div>
 <a className="news36" href={link('92')}>{tr('ดูแผน เหตุผล และสถิติ','View plans, reasons and results')} →</a>
 <p>{tr('คะแนนตามกฎจากรอบล่าสุด · ไม่มีคำสั่งซื้อขาย','Latest research scores · No orders')}{plan?.paused?' · '+labels.paused:''}</p>
 {['BTCUSDT','ETHUSDT','SOLUSDT'].map(s=>{
 const v=plan?.scans[s]
 return <a href={link('35')} key={s} className="coin36"><b>{s.slice(0,3)} <small>/ USDT</small></b>
 <span>{v?labels[v.style]:'—'}</span><strong>{v?v.score+'/100':'—'}</strong><em>{v?labels[v.action]:offline}</em></a>})}
 <a href={link('34')} className="news36">{labels[34]} · {plan?labels[plan.news]:offline} →</a>
 </section>
 <section className="card36"><div className="line36"><h2>{labels[15]}</h2><a href={link('15')}>{tr('รายละเอียด','Details')} →</a></div>
 <p>{tr('เวลาที่ผ่านไปตามปฏิทิน','Elapsed calendar time')}</p>
 <b className="number36">{percent(progress)}</b><div className="meter36"><div style={{width:(progress??0)+'%'}}/></div>
 <p>{tr('สิ้นสุดเร็วที่สุด','Earliest end')} · {study?.end?time(study.end):'—'}</p>
 <p>{tr('นาทีที่ขาด','Missing minutes')} · {f(study?.gaps,0)}</p>
 <a className="news36" href={link('30')}>{tr('รอบถัดไปของ Phase 30','Next Phase 30 slot')} · {data?.groups.lab?.nextSlot?time(data.groups.lab.nextSlot):'—'}</a></section>
 </div>
 <section className="card36">
 <div className="line36"><h2>{tr('พอร์ตและผลตอบแทน','Accounts and returns')}</h2>
 <a href={link(accountGroups[group])}>{tr('เปิดหน้าต้นทาง','Open source view')} →</a></div>
 <div className="switch36">{Object.entries(accountGroups).map(([k,id])=><button key={k} aria-pressed={k===group} onClick={()=>choose(k)}>{labels[id]}</button>)}</div>
 {book?<><p>{book.started?time(book.started)+' · ':''}{labels[book.status??'']??book.status}</p>
 <div className="table36"><table><thead><tr>{['#',tr('พอร์ต','Account'),tr('มูลค่า','Equity'),tr('กำไรสุทธิ','Net P&L'),tr('ผลตอบแทน','Return'),tr('ค่าธรรมเนียม','Fees'),tr('ต้นทุนราคา','Price costs')].map(v=><th key={v}>{v}</th>)}</tr></thead>
 <tbody>{book.rows.map(r=><tr key={r.role}><td>{r.rank??'—'}</td><td>{labels[r.role]??r.role} · {r.currency}</td><td>{f(r.equity)}</td>
 <td className={(r.profit??0)<0?'neg36':r.profit?'pos36':''}>{f(r.profit)}</td><td>{percent(r.percent)}</td><td>{f(r.fee)}</td><td>{f(r.friction)}</td></tr>)}</tbody></table></div></>:<p>{data===undefined?'…':offline}</p>}
 <p>{tr('จัดอันดับภายในกลุ่มเท่านั้น · ต้นทุนราคาตามที่แต่ละระบบบันทึก · — หมายถึงไม่มีข้อมูลหรือข้อมูลไม่พร้อม','Ranked within group only. Price costs reflect each source’s records. A dash means unavailable.')}</p>
 </section></>:<>
 <section className="card36"><h2>{tr('บริการในเครื่อง','Local services')}</h2>
 <p>{tr('ตรวจทุก 30 วินาที · Phase 31–34 และ 36–60, 62–66 ใช้บริการศูนย์วิจัย Phase 28 ร่วมกัน','Checked every 30 seconds. Phases 31–34 and 36–60, 62–66 share the Phase 28 service.')}</p>
 <div className="service36"><b>{tr('บริการ','Service')}</b><span>{tr('สถานะ','Status')}</span><span>{tr('ข้อมูลครบ','Coverage')}</span><small>{tr('ล่าสุด / ปลดล็อก','Last / release')}</small></div>
 {services.map(v=><a className="service36" key={v.phase} href={link(String(v.phase||'shadow'))}>
 <b>{v.phase||'·'} {labels[v.phase||'shadow']}</b>
 <span className={!v.online||v.stale?'neg36':'pos36'}>{!v.online?offline:v.stale?tr('ล่าช้า','Stale'):tr('ตอบสนอง','Online')}</span>
 <span>{v.coverage!=null?percent(100*v.coverage):'—'}</span>
 <small>{v.last?time(v.last):v.release?time(v.release):'—'}</small></a>)}</section>
 </>}
 </div>}
 </main></div>
}
