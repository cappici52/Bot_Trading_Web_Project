import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Value=number|null
type Stats={n:number;days:number;wins:number;gross:Value;normal:Value;stress:Value;up:Value;down:Value}
type Rule=Stats&{cash:Value;edge:Value;halves:Value[];failed:string[]}
type Before={n:number;change:Value;daily:Value;relative:Value;buyShare:Value}
type Groups=Record<string,Record<string,Stats>>
type Panel={start:number;end:number;coverage:number;base:Stats;scores:Record<string,Rule>;before:Record<string,Before>;assets:Groups;sessions:Groups;regimes:Groups}
type Report={pick:string|null;passed:string[];dev:Panel;test:Panel}

export default function Phase71(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [r,set]=useState<Report|null>()
 const [key,period]=useState<'dev'|'test'>('test')
 const [choice,select]=useState('')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study71.json',{signal:c.signal,cache:'no-store'}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(x=>{if(!c.signal.aborted)set(x)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!r)return <main className="workspace">{r===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</main>
 const p=r[key],id=choice||r.pick||Object.keys(p.scores)[0],s=p.scores[id]
 const words:Record<string,string>={
  breakout:tr('ทะลุแนวต้าน','Breakout'),pullback:tr('ซื้อช่วงย่อ','Pullback'),reversion:tr('กลับสู่ค่าเฉลี่ย','Mean reversion'),
  price:tr('ราคา','Price'),volume:tr('เพิ่มปริมาณ','Volume'),pressure:tr('ปริมาณและแรงซื้อ','Volume + buying'),
  up:tr('ขาขึ้น','Uptrend'),flat:tr('ในกรอบ','Range'),down:tr('ขาลง','Downtrend'),
  surge:tr('ขึ้น ≥ 1%','Up ≥ 1%'),drop:tr('ลง ≥ 1%','Down ≥ 1%'),quiet:tr('เปลี่ยนไม่ถึง 1%','Move < 1%'),
  coverage:tr('ข้อมูลครบ ≥99%','Coverage ≥99%'),count:tr('เข้า ≥50 ครั้ง','≥50 trades'),days:tr('อย่างน้อย 20 วัน','≥20 dates'),
  halves:tr('บวกทั้งสองครึ่ง','Positive in both halves'),cash:tr('ขอบล่างเทียบเงินสดบวก','Positive bound vs cash'),
  edge:tr('ขอบล่างเทียบทุกชั่วโมงบวก','Positive bound vs all hours')}
 const name=(k:string)=>k.split('-').map(v=>words[v]??v).join(' · ')
 const date=(ms:number)=>new Date(ms).toISOString().slice(0,10)
 const pct=(v:Value,d=3)=>{
  if(v==null)return '—'
  if(v!==0&&Math.abs(v*100)<.5*10**(-d))return (v*100).toPrecision(2)+'%'
  return f(v*100,d)+'%'
 }
 const gain=(v:Value)=><span className={v==null?'':v>0?'h-up':v<0?'h-down':''}>{pct(v)}</span>
 const head=(labels:string[])=><thead><tr>{labels.map(v=><th key={v}>{v}</th>)}</tr></thead>
 const columns=[tr('จำนวน','Count'),tr('ก่อนต้นทุน','Gross'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','1.5× costs'),tr('ชนะสุทธิ','Net wins'),words.surge,words.drop]
 const cells=(x:Stats)=><><td>{f(x.n,0)}</td><td>{gain(x.gross)}</td><td>{gain(x.normal)}</td><td>{gain(x.stress)}</td>
 <td>{x.n?pct(x.wins/x.n,1):'—'}</td><td>{pct(x.up,1)}</td><td>{pct(x.down,1)}</td></>
 const breakdown=(title:string,g:Groups)=><div className="table-scroll mt-4"><table>{head([title,...columns])}
 <tbody>{Object.entries(g).map(([k,v])=><tr key={k}><td>{words[k]??k}</td>{cells(v[id])}</tr>)}</tbody></table></div>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">71 · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 <a href={routes[72]} className="h-up">{tr('ระยะเวลาถือ','Holding periods')} ↗</a>
 <a href={routes[70]} className="h-up">{tr('จุดเข้าและออก','Entry and exit tests')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('แรงซื้อและพฤติกรรมราคา','Buying pressure and price patterns')}</h1>
 <p>Binance Spot · BTC / ETH / SOL · {tr('ถือ 1 ชั่วโมง ไม่มีการส่งคำสั่ง','One-hour holding period, no orders')}</p></div></div>
 <section className="panel panel-pad">
 <h2>{tr('ผ่านทั้งสองช่วง','Passed both periods')} · {r.passed.length}/9 {r.passed.map(name).join(', ')}</h2>
 <p>★ {tr('เลือกจากผลเมื่อต้นทุนสูงในปี 2024','Selected at higher costs in 2024')} · {r.pick?name(r.pick):'—'}</p>
 <div className="meta-nav my-4">{(['dev','test'] as const).map(k=><button key={k} aria-pressed={key===k} onClick={()=>period(k)}>
 {k==='dev'?tr('คัดเลือก 2024','Development 2024'):tr('ตรวจซ้ำ 2025','Validation 2025')}</button>)}</div>
 <p>{date(p.start)} – {date(p.end-1)} UTC · {tr('ข้อมูลครบ','Coverage')} {pct(p.coverage,1)}</p>
 <p className="hint">{tr('เลือกแถวเพื่อดูรายละเอียด ผลตอบแทนเฉลี่ยต่อครั้ง สองคอลัมน์สุดท้ายคือสัดส่วนการเคลื่อนไหวแรงในชั่วโมงถัดไปก่อนต้นทุน','Select a rule for details. Returns are averages per trade. Last two columns show the frequency of large gross moves over the following hour.')}</p>
 <div className="table-scroll"><table>{head([tr('วิธีและตัวกรอง','Rule and filter'),...columns])}
 <tbody><tr><td>{tr('ทุกชั่วโมง','All hours')}</td>{cells(p.base)}</tr>
 {Object.entries(p.scores).map(([k,v])=><tr className={k===id?'h-selected':''} key={k} onClick={()=>select(k)}>
 <td><button aria-pressed={k===id} onClick={()=>select(k)}>{k===r.pick?'★ ':''}{name(k)}</button></td>{cells(v)}</tr>)}</tbody></table></div>
 <p className="hint">{tr('ค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อขา กรณีต้นทุนสูงเพิ่มทั้งคู่ 50%','Fees 0.10% and slippage 0.05% per side. Stress raises both by 50%.')}</p>
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{name(id)} · {s.days} {tr('วัน','days')}</h2>
 <p className="gold">{s.failed.length?tr('เกณฑ์ที่ยังไม่ผ่าน','Unmet criteria')+' · '+s.failed.map(k=>words[k]).join(' · '):tr('ผ่านช่วงนี้','Passed this period')}</p>
 <p>{tr('สุทธิครึ่งแรก / ครึ่งหลัง','Net first / second half')} · {gain(s.halves[0])} / {gain(s.halves[1])}</p>
 <p>{tr('ขอบล่างเมื่อต้นทุนสูง เทียบเงินสด / ทุกชั่วโมง','Stressed lower bounds vs cash / all hours')} · {gain(s.cash)} / {gain(s.edge)}</p>
 {breakdown(tr('เหรียญ','Asset'),p.assets)}{breakdown(tr('เวลาเข้าไทย','Thai entry time'),p.sessions)}{breakdown(tr('ตลาด 24 ชม.','24h regime'),p.regimes)}
 <p className="hint">{tr('แยกกลุ่มเพื่อสำรวจเท่านั้น ขาขึ้นและลงใช้การเปลี่ยนแปลงเกิน ±1% ใน 24 ชั่วโมง เครื่องหมายขีดคือไม่มีผลที่คำนวณได้','Subgroups are descriptive. Trends use 24-hour returns beyond ±1%. Dashes mean results are unavailable.')}</p>
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('ก่อนราคาขยับแรง มีอะไรเกิดขึ้น','What preceded large moves?')}</h2>
 <p className="hint">{tr('ค่ามัธยฐานจากทุกชั่วโมง แบ่งกลุ่มตามผลที่เกิดขึ้นภายหลัง ไม่ใช้ผลอนาคตเลือกสัญญาณ','Medians across all hours grouped by subsequent outcomes. Future outcomes never select trades.')}</p>
 <div className="table-scroll"><table>{head([tr('ชั่วโมงถัดไป','Next hour'),tr('จำนวน','Count'),tr('ก่อนหน้า 1 ชม.','Prior 1h'),tr('ก่อนหน้า 24 ชม.','Prior 24h'),tr('ปริมาณเท่าของปกติ','Relative volume'),tr('สัดส่วนซื้อเชิงรุก','Taker buy share')])}
 <tbody>{Object.entries(p.before).map(([k,v])=><tr key={k}><td>{words[k]}</td><td>{f(v.n,0)}</td><td>{pct(v.change)}</td><td>{pct(v.daily)}</td><td>{v.relative==null?'—':f(v.relative,2)+'×'}</td><td>{pct(v.buyShare,2)}</td></tr>)}</tbody></table></div>
 <details className="mt-4"><summary>{tr('กฎและข้อจำกัด','Rules and limitations')}</summary>
 <p>{tr('ทะลุแนวต้านเมื่อปิดเหนือจุดสูงสุด 24 ชั่วโมงก่อนหน้า ซื้อช่วงย่อเมื่อ 24 ชั่วโมงบวกเกิน 1% ชั่วโมงล่าสุดลงอย่างน้อย 0.3% แต่ยังเหนือค่าเฉลี่ยเดิม 24 ชั่วโมง กลับสู่ค่าเฉลี่ยเมื่อปิดต่ำกว่าค่าเฉลี่ยเดิมเกิน 2 ส่วนเบี่ยงเบนมาตรฐาน','Breakout closes above the prior 24-hour high. Pullback requires a 24h rise above 1%, a one-hour drop of at least 0.3% and a close above the prior 24h mean. Reversion closes more than two standard deviations below that mean.')}</p>
 <p>{tr('ปริมาณอย่างน้อย 1.5 เท่าของมัธยฐาน 24 ชั่วโมงก่อนหน้า ตัวกรองแรงซื้อเพิ่มเงื่อนไขซื้อเชิงรุกอย่างน้อย 55% รอหนึ่งนาทีหลังปิดแท่ง แล้วใช้ราคาเปิดห่างกัน 60 นาที','Volume is at least 1.5× the previous 24-hour median. Buying pressure additionally requires ≥55% taker buying. Wait one minute after close, then compare opens 60 minutes apart.')}</p>
 <p>{tr('สุ่มซ้ำช่วง 7 วันพร้อมกันทุกเหรียญ 10,000 รอบ ปรับสำหรับ 36 การเปรียบเทียบ ประวัติเคยใช้วิจัยแล้ว ผลไม่ใช่ผลตอบแทนพอร์ต','10,000 joint seven-day block resamples adjusted for 36 comparisons. Histories were previously studied. These are not portfolio returns.')}</p></details>
 </section></main>
}
