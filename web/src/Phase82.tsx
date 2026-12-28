import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Amounts={gross:number;fee:number;slip:number;net:number}
type Trade=Amounts&{symbol:string;t:number;flipped:boolean}
type Stats=Amounts&{n:number;grossWins:number;wins:number;flipped:number;scenarios:number[]}
type Result=Stats&{assets:Record<string,Stats&{rows:Trade[]}>}
type Report={panels:Record<string,Record<string,Result>>}

export default function Phase82(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,choose]=useState('first'),[method,select]=useState('original')
 const [symbol,focus]=useState(''),[only,flip]=useState(true)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study82.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!report)return <main className="workspace">{report===null?tr('ยังไม่มีรายงาน โปรดรัน python -m server.phase82','Report unavailable. Run python -m server.phase82'):'…'}</main>
 const periods:Record<string,string>={first:tr('ม.ค.–เม.ย. 2024','Jan–Apr 2024'),second:tr('พ.ค.–ส.ค. 2024','May–Aug 2024')}
 const names:Record<string,string>={original:'Phase 74',fixed:tr('คงที่ · Phase 79','Fixed · Phase 79'),walk:tr('ฝึกใหม่ · Phase 80','Monthly · Phase 80')}
 const panels=report.panels,p=panels[period],s=p[method]
 const assets=Object.entries(s.assets).sort((a,b)=>b[1].net-a[1].net)
 const trades=assets.filter(([k])=>!symbol||symbol===k).flatMap(([,a])=>a.rows).filter(r=>!only||r.flipped).sort((a,b)=>a.t-b.t)
 const gain=(v:number,d=2)=><span className={v<0?'h-down':v>0?'h-up':''}>{f(v,d)}</span>
 const head=(a:string[])=><thead><tr>{a.map(k=><th key={k}>{k}</th>)}</tr></thead>
 const labels=[tr('ก่อนต้นทุน','Gross'),tr('ค่าธรรมเนียม','Fees'),tr('ราคาคลาดเคลื่อน','Slippage'),tr('สุทธิ','Net')]
 const cells=(r:Amounts,d=2)=><><td>{gain(r.gross,d)}</td><td>{f(r.fee,d)}</td><td>{f(r.slip,d)}</td><td>{gain(r.net,d)}</td></>
 const summary=(a:Stats)=><><td>{a.n}</td>{cells(a)}<td>{a.flipped} / {a.grossWins}</td></>
 const columns=[tr('เทรด','Trades'),...labels,tr('พลิก / เคยชนะก่อนต้นทุน','Flipped / gross wins')]
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">82 · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 <a className="h-up" href={routes[83]}>Phase 83 ↗</a>
 <a className="h-up" href={routes[81]}>Phase 81 ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('ขาดทุนเพราะราคาหรือต้นทุน','Price moves and trading costs')}</h1>
 <p>{tr('เงินจำลอง 10,000 USDT ต่อช่วง ทุกจำนวนเงินเป็น USDT พอร์ตกรองใช้เทรดบางส่วนจากพอร์ตเดิม','10,000 simulated USDT per window. All amounts in USDT. Filtered portfolios reuse subsets of original trades.')}</p></div></div>
 <section className="panel panel-pad">
 <div className="meta-nav my-3">{Object.entries(periods).map(([k,v])=><button key={k} aria-pressed={period===k} onClick={()=>{choose(k);focus('')}}>{v}</button>)}</div>
 <div className="table-scroll"><table>{head([tr('เลือกพอร์ต','Select portfolio'),...columns])}
 <tbody>{Object.entries(p).map(([k,v])=><tr key={k} className={method===k?'h-selected':''}><td><button aria-pressed={method===k} onClick={()=>{select(k);focus('')}}>{names[k]}</button></td>{summary(v)}</tr>)}</tbody></table></div>
 <p className="hint">{tr('ก่อนต้นทุนใช้จำนวนเหรียญที่ซื้อในพอร์ตจำลองเดิม หักค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อข้าง นับว่าพลิกเมื่อก่อนหักเป็นบวกและสุทธิไม่เกินศูนย์','Gross uses original simulated quantities. Each side charges 0.10% fees and 0.05% slippage. Flipped trades went from a positive gross result to zero or less.')}</p>
 <h2 className="mt-4">{tr('จำลองซ้ำเมื่อเปลี่ยนต้นทุน','Replay with different costs')} · {names[method]}</h2>
 <div className="table-scroll"><table>{head([tr('ไม่มีต้นทุน','No costs'),'×0.5',tr('เดิม ×1','Base ×1'),'×1.5'])}
 <tbody><tr>{s.scenarios.map((v,i)=><td key={i}>{gain(v)}</td>)}</tr></tbody></table></div>
 <details><summary>{tr('ทำไมผลแบบไม่มีต้นทุนต่างจากก่อนต้นทุน','Why the zero-cost replay differs from gross')}</summary>
 <p>{tr('เวลาและราคาอ้างอิงในการซื้อขายเหมือนเดิมทุกกรณี แต่เมื่อเปลี่ยนต้นทุน จำนวนเหรียญที่ซื้อและเงินที่ลงครั้งต่อไปจะเปลี่ยนตามยอดคงเหลือ กรณีไม่มีต้นทุนใช้วิเคราะห์เท่านั้น','Entry and exit times and reference prices are identical. Costs affect quantities and subsequent balances as each asset compounds independently. Zero costs are hypothetical.')}</p></details>
 </section>
 <section className="panel panel-pad mt-4"><h2>{tr('ผลรายเหรียญ','Asset contributions')} · {names[method]}</h2>
 <div className="table-scroll max-h-96"><table>{head([tr('เลือกเหรียญ','Select asset'),...columns])}
 <tbody>{assets.map(([k,a])=><tr key={k} className={symbol===k?'h-selected':''}><td><button aria-pressed={symbol===k} onClick={()=>{focus(k);flip(false)}}>{k}</button></td>{summary(a)}</tr>)}</tbody></table></div></section>
 <section className="panel panel-pad mt-4"><h2>{tr('รายเทรด','Trade journal')} · {symbol||tr('ทุกเหรียญ','All assets')} · {trades.length}</h2>
 <div className="meta-nav my-3"><button aria-pressed={only} onClick={()=>flip(!only)}>{tr('เฉพาะกำไรที่พลิก','Only flipped trades')}</button>
 <button onClick={()=>{focus('');flip(false)}}>{tr('ดูทุกรายการ','Show all trades')}</button></div>
 <div className="table-scroll max-h-96"><table>{head([tr('เวลาเข้า','Entry'),tr('เหรียญ','Asset'),...labels])}
 <tbody>{trades.map(r=><tr key={r.symbol+r.t}><td>{time(r.t)}</td><td>{r.symbol}</td>{cells(r,4)}</tr>)}</tbody></table></div>
 {!trades.length&&<p>{tr('ไม่มีรายการตรงเงื่อนไข','No matching trades')}</p>}</section></main>
}
