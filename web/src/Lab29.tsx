import {useEffect,useState} from 'react'
import {ChartSpline} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Gap={start:number;end:number;login:number|null;minutes:number;kind:string}
type Coverage={total:number;rows:Gap[]}
type Gaps={at:number;events:boolean;'15'?:Coverage;'16'?:Coverage}
type Result={total:number;dd:number;stress:number;exposure:number;weeks:number;whips:number
 lower:number;loss:number;dd95:number;p5:number;shock:number;curve:number[];targets:number[]
 states:Record<string,{n:number;total:number|null}>;checks?:Record<string,boolean>
 events:{peak:number;trough:number;recovery:number|null;dd:number}[]
 losses:{start:number;end:number;net:number;whip:boolean}[]}
type Panel={start:number;end:number;n:number;rows:Record<string,Result>}
type Data={error:boolean;journal:{rule:string;event:number;target:number;cash:number;units:number}[]
 result?:{passed:string[];prior?:{start:number;end:number;total:number;dd:number}
 plan:{start:number;end:number;release:number};panels:Record<string,Panel>}}

function useLocal<T>(path:string,interval:number){
 const [data,set]=useState<T>(),[error,fail]=useState(false)
 useEffect(()=>{
   const c=new AbortController()
   let id=0
   async function load(){
     try{
       const r=await fetch(path,{cache:'no-store',signal:c.signal})
       if(!r.ok)throw Error()
       const d=await r.json()
       if(!c.signal.aborted){set(d);fail(false)}
     }catch{if(!c.signal.aborted)fail(true)}
     if(!c.signal.aborted)id=window.setTimeout(load,interval)
   }
   void load()
   return ()=>{c.abort();clearTimeout(id)}
 },[path,interval])
 return {data,error}
}

export default function Lab29(){
 const {language,setLanguage,t,format,timestamp}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const {data,error}=useLocal<Data>('/api/exposure',30000)
 const {data:g,error:gapError}=useLocal<Gaps>('/api/gaps',900000)
 const [key,pick]=useState('confirmed'),[panel,choose]=useState('dev')
 const [point,hover]=useState<number>()
 const d=data?.result,p=d?.panels[panel],x=p?.rows[key],hold=p?.rows.hold
 const names:Record<string,string>={hold:tr('ซื้อถือ','Buy & hold'),cash:tr('เงินสด','Cash'),trend:'SMA 200',
 vote:tr('เสียงข้างมาก','Majority'),confirmed:tr('ยืนยัน 2 สัปดาห์','Two-week confirmation'),
 dynamic:tr('ปรับตามความเสี่ยง','Dynamic'),staged:tr('ทยอยปรับ','Staged'),
 early:'BTCUSDT · 2018–20',dev:'BTCUSDT · 2022–24',transfer:'BTCUSDC · 2020–22',future:tr('ชุดอนาคต','Prospective'),
 up:tr('ขึ้น','Up'),range:tr('ออกข้าง','Sideways'),down:tr('ลง','Down'),session:tr('ตรงกับช่วงออกจาก Windows','Windows session gap'),
 waiting:tr('รอข้อมูล','Waiting'),feed:tr('พบการหลุดของฟีด','Feed disconnect logged'),unknown:tr('ไม่ทราบสาเหตุ','Unknown')}
 const checks:Record<string,string>={net:tr('สุทธิบวก','Positive net'),stress:tr('บวกเมื่อต้นทุนสูง','Positive stress return'),
 beat:tr('ชนะซื้อถือ','Beats hold'),dd:tr('ลด DD ≥ 30%','DD reduction ≥ 30%'),interval:tr('ขอบล่างบวก','Positive lower bound'),shock:tr('ทุนยังเหลือหลังวิกฤต','Positive wealth after shock')}
 const pct=(v?:number|null)=>v==null?'—':format(v*100)+'%'
 const tone=(v?:number|null)=>v==null||v===0?'':v>0?'h-up':'h-down'
 const day=(v:number)=>new Date(v).toISOString().slice(0,10)
 const heads=(a:string[])=><thead><tr>{a.map(v=><th key={v}>{v}</th>)}</tr></thead>
 const metric=(k:string,v:string,c='')=><div key={k}><dt>{k}</dt><dd className={c}>{v}</dd></div>
 const net=tr('สะสมสุทธิ','Net return'),whip=tr('สัญญาณหลอก','Whipsaws'),unavailable=tr('ข้อมูลไม่พร้อม','Unavailable')
 const i=Math.min(point??p?.n??0,p?.n??0)
 const max=x&&hold?Math.max(...x.curve,...hold.curve)*1.05:1
 const y=(v:number)=>155-150*v/max
 const line=(r:Result)=>r.curve.map((v,j)=>[850*j/(r.curve.length-1),y(v)].join(',')).join(' ')
 const gapPanel=(phase:'15'|'16')=>{
   const v=g?.[phase]
   return <section key={phase} className="panel panel-pad">
    <h2>Phase {phase} · {v?format(v.total,0)+' '+tr('นาทีที่ขาด','missing minutes'):unavailable}</h2>
    {v&&<div className="table-scroll"><table>{heads([tr('เริ่มขาด','First missing'),tr('กลับมา','Resumed'),tr('นาที','Min'),tr('หลักฐาน','Evidence')])}
    <tbody>{v.rows.map(r=><tr key={r.start}><td>{timestamp(r.start)}</td><td>{timestamp(r.end)}</td><td>{r.minutes}</td><td>{names[r.kind]}{r.login&&<div className="hint">{tr('เข้า','Login')} {timestamp(r.login)}</div>}</td></tr>)}</tbody></table></div>}
   </section>
 }
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><ChartSpline className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 29</span>
 <a href="http://127.0.0.1:8791/">{t('Phase 28 · Research center')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{t('Phase 29 · BTC exposure')}</h1><p>{tr('ปรับทุกวันจันทร์จากข้อมูลปิดวันเสาร์ · เงินจำลองเท่านั้น','Monday allocation from Saturday closes · Paper only')}</p></div>
 {d&&<strong className={d.passed.length?'h-up':'gold'}>Forward Test · {d.passed.length} / 4</strong>}</div>
 {(error||data?.error)&&<p role="alert" className="gold">{unavailable} · data/phase29/service.log</p>}
 {!d&&!error&&!data?.error&&<p>{tr('กำลังตรวจข้อมูล','Checking data')}</p>}
 {d&&p&&x&&hold&&<>
 <nav className="meta-nav">{Object.keys(d.panels).map(k=><button key={k} aria-pressed={panel===k} onClick={()=>{choose(k);hover(undefined)}}>{names[k]}</button>)}</nav>
 {panel==='transfer'&&<p className="gold">{tr('คู่ใหม่ใช้ USDC และมีช่วงเวลาทับกับ BTCUSDT จึงยังไม่ยืนยันผลงานในอนาคต','New USDC quote with overlapping BTC dates. This is not independent future evidence.')}</p>}
 <section className="panel panel-pad">
 <div className="desk-row"><strong className="h-up">━ {names[key]} {pct(x.curve[i]-1)}</strong>
 <strong className="gold">━ {names.hold} {pct(hold.curve[i]-1)}</strong>
 <span className="ms-auto hint">{day(p.start+i*604800000)} UTC · {i<p.n?'BTC '+pct(x.targets[i]):tr('ปิดรอบ','End')}</span></div>
 <svg role="img" aria-label={tr('ผลสะสมและสัดส่วน BTC รายสัปดาห์','Weekly return and BTC allocation')} viewBox="0 0 850 210" width="100%" height="215" preserveAspectRatio="none"
 onPointerMove={e=>{const b=e.currentTarget.getBoundingClientRect();hover(Math.round(Math.max(0,Math.min(1,(e.clientX-b.left)/b.width))*p.n))}} onPointerLeave={()=>hover(undefined)}>
 <line x1="0" x2="850" y1={y(1)} y2={y(1)} stroke="#708397" strokeDasharray="4 4"/>
 {[hold,x].map((r,j)=><polyline key={j} points={line(r)} fill="none" stroke={j?'#52dfbd':'#ffbf57'} strokeWidth="2" vectorEffect="non-scaling-stroke"/>)}
 {x.targets.map((w,j)=><rect key={j} x={850*j/p.n} y={205-w*36} width={850/p.n-.4} height={36*w} fill="#458dcc"/>)}
 <line x1={850*i/p.n} x2={850*i/p.n} y1="0" y2="205" stroke="#8796ac"/>
 </svg>
 <p className="hint">{tr('เส้นประคือทุนเริ่มต้น แท่งฟ้าคือเป้าหมาย BTC เลือกแถวเพื่อดูรายละเอียด ต้นทุนต่อฝั่ง 0.15% และ 0.225% เมื่อเพิ่มต้นทุน','Dashed line marks starting capital. Blue bars show BTC targets. Select a row for details. Costs per side are 0.15% and 0.225% under stress.')}</p>
 <div className="table-scroll"><table>{heads([tr('วิธี','Method'),net,'Max DD',tr('ต้นทุนสูง','Stress'),tr('สัดส่วนเฉลี่ย','Mean weight'),whip])}
 <tbody>{Object.entries(p.rows).map(([k,r])=><tr key={k} className={k===key?'h-selected':''} onClick={()=>pick(k)}>
 <td><button aria-pressed={k===key}>{names[k]}</button></td><td className={tone(r.total)}>{pct(r.total)}</td><td>{pct(r.dd)}</td>
 <td>{pct(r.stress)}</td><td>{pct(r.exposure)}</td><td>{r.whips}</td></tr>)}</tbody></table></div>
 {x.checks&&<div className="desk-row">{Object.entries(x.checks).map(([k,v])=><span key={k} className={v?'h-up':'h-down'}>{v?'✓':'✕'} {checks[k]}</span>)}</div>}
 </section>
 <div className="meta-pair">
 <section className="panel panel-pad"><h2>Monte Carlo × 10,000 · {names[key]}</h2>
 <dl className="hz-list">{metric(tr('เส้นทางขาดทุน','Loss paths'),pct(x.loss))}{metric(tr('ผลสะสม P5','Net P5'),pct(x.p5))}
 {metric('DD P95',pct(x.dd95))}{metric(tr('ขอบล่างส่วนเกินรายสัปดาห์','Weekly excess floor'),pct(x.lower))}
 {metric(tr('ผลสะสมเมื่อต้นทุนสูงและ BTC ร่วง 30%','Stress plus 30% BTC drop'),pct(x.shock))}</dl>
 <p className="hint">{tr('สุ่มช่วง 4 สัปดาห์ วิกฤตสมมติหัก 30% ของส่วนที่ลงทุนเมื่อสัดส่วนสูงสุด ผลจำลองไม่รับประกันกำไร','Four-week blocks. The hypothetical shock removes 30% of the maximum invested share. Simulations do not guarantee profits.')}</p></section>
 <section className="panel panel-pad"><h2>{tr('ผลตามสภาวะตลาด','Market regimes')}</h2>
 <div className="table-scroll"><table>{heads([tr('ตลาด','Regime'),tr('สัปดาห์','Weeks'),net])}
 <tbody>{Object.entries(x.states).map(([k,r])=><tr key={k}><td>{names[k]}</td><td>{r.n}</td><td className={tone(r.total)}>{pct(r.total)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ตามระยะห่างจากค่าเฉลี่ย 200 วัน ณ เวลาตัดสินใจ ช่วง ±5% ถือว่าออกข้าง','Based on distance to SMA200 at decision time. Within ±5% counts as sideways.')}</p></section></div>
 <div className="meta-pair"><section className="panel panel-pad"><h2>{tr('ช่วงขาดทุนจากจุดสูงสุด ≥ 10%','Drawdown episodes ≥ 10%')} · {x.events.length}</h2>
 <div className="table-scroll"><table>{heads([tr('จุดสูงสุด','Peak'),tr('จุดต่ำสุด','Trough'),tr('ฟื้นตัว','Recovery'),'DD'])}
 <tbody>{x.events.map(r=><tr key={r.peak}><td>{day(r.peak)}</td><td>{day(r.trough)}</td><td>{r.recovery?day(r.recovery):tr('ยังไม่ฟื้น','Open')}</td><td className="h-down">{pct(r.dd)}</td></tr>)}</tbody></table></div></section>
 <section className="panel panel-pad"><h2>{tr('รอบที่ขาดทุน','Losing rounds')} · {x.losses.length}</h2>
 <div className="table-scroll"><table>{heads([tr('เข้า','In'),tr('ออก','Out'),net,whip])}
 <tbody>{x.losses.map(r=><tr key={r.start}><td>{day(r.start)}</td><td>{day(r.end)}</td><td className="h-down">{pct(r.net)}</td><td>{r.whip?'✓':'—'}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('นับสัญญาณหลอกเมื่อออกหมดตามสัญญาณภายใน 14 วันแล้วขาดทุน ไม่นับการบังคับขายวันสุดท้าย','Whipsaws are losing signal exits within 14 days. Forced final sales are excluded.')}</p></section></div>
 <section className="panel panel-pad"><h2>{tr('กำหนดการทดสอบชุดอนาคต','Prospective schedule')}</h2>
 <p>{day(d.plan.start)} – {day(d.plan.end)} UTC · {tr('เปิดผล','Release')} {day(d.plan.release)} UTC</p>
 <p className="hint">{d.passed.length?d.passed.join(', '):tr('ยังไม่มีตัวผ่านครบทุกชุด จึงไม่เปิดสถานะจำลอง','No strategy passes every panel. Entries are disabled.')}</p>
 {data?.journal.map(r=><p key={r.rule+r.event}>{names[r.rule]} · {timestamp(r.event)} · {format(r.units,8)} BTC · {format(r.cash)} USDT</p>)}
 {d.prior&&<details><summary>{tr('เทียบ Phase 23 แบบหลายสินทรัพย์','Phase 23 multi-asset reference')}</summary>
 <p>{day(d.prior.start)} – {day(d.prior.end)} UTC · {net} {pct(d.prior.total)} · DD {pct(d.prior.dd)}</p>
 <p className="hint">{tr('คนละช่วงและสินทรัพย์ จึงเปรียบเทียบตรง ๆ ไม่ได้','Dates and assets differ. Direct rankings are inappropriate.')}</p></details>}</section>
 </>}
 <h2>{tr('ช่วงข้อมูลพอร์ตที่ขาด','Portfolio recording gaps')}</h2>
 {gapError?<p className="gold">{unavailable}</p>:!g?<p>…</p>:<>
 <p className="hint">{timestamp(g.at)} · {tr('ตรวจนาทีที่ขาดระหว่างบันทึกจริง แสดงเวลาท้องถิ่น หลักฐานตรงเวลาไม่ได้พิสูจน์สาเหตุ','Missing minutes between marks. Local times. Coincidence does not establish causation.')}{!g.events&&tr(' ไม่มีบันทึก Windows ให้เทียบ',' Windows events unavailable.')}</p>
 <div className="meta-pair">{gapPanel('15')}{gapPanel('16')}</div></>}
 </main>
}
