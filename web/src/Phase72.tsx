import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type V=number|null
type Metrics={n:number;wins:number;gross:V;normal:V;stress:V;hour:V;mfe:V;mae:V;best:V;worst:V}
type Row=Metrics&{days:number;matched:Metrics;assets:Record<string,Metrics>;halves:V[];failed:string[];cash:V;edge:V;market:V}
type Panel={start:number;end:number;coverage:number;slots:number;scores:Record<string,Record<string,Row>>;market:Record<string,Metrics>}
type Report={dev:Panel;test:Panel;pick:[string,string]|null;passed:[string,string][]}

export default function Phase72(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,change]=useState<'dev'|'test'>('test')
 const [choice,choose]=useState<[string,string]>()
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study72.json',{signal:c.signal,cache:'no-store'}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!report)return <main className="workspace">{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</main>
 const p=report[period], [rule,h]=choice??report.pick??['pullback-volume','1']
 const scores=p.scores[rule],v=scores[h],hours=Object.keys(scores)
 const words:Record<string,string>={
  breakout:tr('ทะลุแนวต้าน','Breakout'),pullback:tr('ซื้อช่วงย่อ','Pullback'),reversion:tr('กลับสู่ค่าเฉลี่ย','Mean reversion'),
  price:tr('ราคา','Price'),volume:tr('ปริมาณสูง','Volume'),pressure:tr('ปริมาณและแรงซื้อ','Volume + buying'),
  coverage:tr('ข้อมูลครบ ≥99%','Coverage ≥99%'),count:tr('เข้า ≥50 ครั้ง','≥50 trades'),days:tr('อย่างน้อย 20 วัน','≥20 dates'),
  halves:tr('บวกทั้งสองครึ่ง','Positive in both halves'),cash:tr('ขอบล่างเทียบเงินสดบวก','Positive bound vs cash'),
  market:tr('ขอบล่างเทียบเข้าทุกชั่วโมงบวก','Positive bound vs all starts'),edge:tr('ขอบล่างเทียบถือ 1 ชั่วโมงบวก','Positive bound vs 1h')}
 const name=(k:string)=>k.split('-').map(s=>words[s]).join(' · ')
 const duration=(s:string)=>Number(s)>=72?Number(s)/24+tr(' วัน','d'):s+tr(' ชม.','h')
 const date=(t:number)=>new Date(t).toISOString().slice(0,10)
 const pct=(n:V,d=3)=>n==null?'—':(n!==0&&Math.abs(n*100)<.5*10**-d?(n*100).toPrecision(2):f(n*100,d))+'%'
 const gain=(n:V)=><span className={n==null?'':n>0?'h-up':n<0?'h-down':''}>{pct(n)}</span>
 const head=(items:string[])=><thead><tr>{items.map(k=><th key={k}>{k}</th>)}</tr></thead>
 const win=(r:Metrics)=>r.n?pct(r.wins/r.n,1):'—'
 const star=(k:string,t:string)=>report.pick?.[0]===k&&report.pick[1]===t
 const card=(label:string,n:V)=><div className="rounded border border-slate-700 p-4"><p className="hint">{label}</p><strong className="text-2xl">{gain(n)}</strong></div>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">72 · {tr('วิจัยย้อนหลัง','Historical research')}</span>
 <a href={routes[73]} className="h-up">{tr('พอร์ตสวิง 7 วัน','Swing portfolio')} ↗</a>
 <a href={routes[71]} className="h-up">{tr('กฎสัญญาณ','Signal rules')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('ถือกี่ชั่วโมงถึงคุ้มต้นทุน','Holding periods and trading costs')}</h1>
 <p>Binance Spot · BTC / ETH / SOL · {tr('ผลเฉลี่ยต่อเทรดจำลอง ไม่มีการส่งคำสั่ง','Average per simulated trade. No orders.')}</p></div></div>
 <section className="panel panel-pad">
 <h2>{tr('ผ่านทั้งสองช่วง','Passed both periods')} · {report.passed.length}/45</h2>
 {report.passed.map(([k,t])=><p key={k+t}>{name(k)} · {duration(t)}</p>)}
 <p>★ {tr('คัดจากปี 2024 เมื่อต้นทุนสูง','Selected under higher costs in 2024')} · {report.pick?name(report.pick[0])+' · '+duration(report.pick[1]):'—'}</p>
 <div className="meta-nav my-4">{(['dev','test'] as const).map(k=><button key={k} aria-pressed={period===k} onClick={()=>change(k)}>
 {k==='dev'?tr('คัดเลือก 2024','Development 2024'):tr('ตรวจซ้ำ 2025','Validation 2025')}</button>)}</div>
 <p>{date(p.start)} – {date(p.end-1)} UTC · {tr('รอบรายเหรียญ','Asset hours')} {f(p.slots,0)} · {tr('ข้อมูลครบ','Coverage')} {pct(p.coverage,1)}</p>
 <p className="hint">{tr('เลือกช่องเพื่อดูรายละเอียด ตัวเลขคือผลสุทธิเมื่อตัดสถานะซ้อนต่อเหรียญ 1 ชั่วโมงเป็นตัวเทียบ','Select a cell for details. Net returns exclude overlapping positions per asset. One hour is the reference.')}</p>
 <div className="table-scroll"><table>{head([tr('วิธี','Rule'),...hours.map(duration)])}
 <tbody>{Object.entries(p.scores).map(([k,rows])=><tr key={k} className={rule===k?'h-selected':''}>
 <td>{name(k)}</td>{hours.map(t=><td key={t}><button aria-label={name(k)+' '+duration(t)} aria-pressed={rule===k&&h===t}
 className={'px-2 py-1 rounded '+(rule===k&&h===t?'ring-1 ring-emerald-300':'')} onClick={()=>choose([k,t])}>
 {star(k,t)?'★ ':''}{gain(rows[t].normal)}</button></td>)}</tr>)}</tbody></table></div>
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{name(rule)} · {duration(h)} · {v.n} {tr('เทรด','trades')} · {v.days} {tr('วันเข้า','entry dates')}</h2>
 <div className="hz-grid my-3">{card(tr('สุทธิเมื่อไม่ถือซ้อน','Net, no overlap'),v.normal)}{card(tr('ถือ 1 ชม. ที่จุดเข้าเดียวกัน','Same entries held 1h'),v.hour)}
 {card(tr('สุทธิเมื่อนับทุกสัญญาณ','Net, all signals'),v.matched.normal)}</div>
 <p className="gold">{v.failed.length?tr('เกณฑ์ที่ยังไม่ผ่าน','Unmet criteria')+' · '+v.failed.map(k=>words[k]).join(' · '):tr('ผ่านช่วงนี้','Passed this period')}</p>
 <p>{tr('ครึ่งแรก / ครึ่งหลัง','First / second half')} · {gain(v.halves[0])} / {gain(v.halves[1])} · {tr('ชนะ','Wins')} {v.wins}/{v.n} · {win(v)}</p>
 <p className="hint">{tr('ขอบล่างเมื่อต้นทุนสูง เทียบเงินสด / ถือ 1 ชม. / เข้าทุกชั่วโมงแล้วถือเท่ากัน','Stressed lower bounds vs cash / 1h / all hourly starts at this horizon')} · {gain(v.cash)} / {h==='1'?'—':gain(v.edge)} / {gain(v.market)}</p>
 <div className="table-scroll mt-4"><table>{head([tr('ระยะ','Hold'),tr('เข้า','Trades'),tr('ก่อนต้นทุน','Gross'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','1.5× costs'),tr('ชนะ','Win rate'),tr('ขึ้นสูงสุด¹','Peak¹'),tr('ลงต่ำสุด¹','Trough¹'),tr('ทุกสัญญาณ','All signals'),tr('เข้าทุกชั่วโมง','All starts')])}
 <tbody>{hours.map(t=>{const a=scores[t];return <tr key={t} className={h===t?'h-selected':''}><td><button onClick={()=>choose([rule,t])}>{duration(t)}</button></td>
 <td>{a.n}</td><td>{gain(a.gross)}</td><td>{gain(a.normal)}</td><td>{gain(a.stress)}</td><td>{win(a)}</td><td>{gain(a.mfe)}</td><td>{gain(a.mae)}</td><td>{gain(a.matched.normal)} ({a.matched.n})</td><td>{gain(p.market[t].normal)}</td></tr>})}</tbody></table></div>
 <p className="hint">¹ {tr('มัธยฐานของจุดสูงสุดและต่ำสุดเทียบราคาเข้า ก่อนต้นทุน ใช้อธิบายเส้นทางราคาเท่านั้น ไม่มีการขายที่จุดเหล่านั้น','Median peak and trough relative to entry before costs. These are observed excursions, not simulated exits.')}</p>
 <p>{tr('สุดขั้วที่พบในกลุ่มที่เลือก','Observed extremes for the selection')} · {gain(v.best)} / {gain(v.worst)}</p>
 <div className="table-scroll mt-4"><table>{head([tr('เหรียญ','Asset'),tr('เข้า','Trades'),tr('ชนะ','Win rate'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','1.5× costs'),tr('ขึ้นสูงสุด¹','Peak¹'),tr('ลงต่ำสุด¹','Trough¹')])}
 <tbody>{Object.entries(v.assets).map(([k,a])=><tr key={k}><td>{k}</td><td>{a.n}</td><td>{win(a)}</td><td>{gain(a.normal)}</td><td>{gain(a.stress)}</td><td>{gain(a.mfe)}</td><td>{gain(a.mae)}</td></tr>)}</tbody></table></div>
 <details className="mt-4"><summary>{tr('วิธีทดลองและข้อจำกัด','Method and limitations')}</summary>
 <p>{tr('ใช้กฎ Phase 71 รอหนึ่งนาทีแล้วเข้าที่ราคาเปิด ขายเมื่อครบเวลาเท่านั้น หักค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อขา ไม่ใช้จุดหยุด ไม่มีการทบต้น','Phase 71 signals, one-minute delay, open-to-open timed exits. Fees 0.10% and slippage 0.05% per side. No stops or compounding.')}</p>
 <p>{tr('ตัดช่วงท้าย 7 วันในแต่ละชุดเพื่อให้ทุกวิธีมีข้อมูลครบ ถือได้ทีละสถานะต่อเหรียญในแต่ละวิธี ส่วนทุกสัญญาณนับซ้ำได้ จึงไม่ใช่ผลพอร์ต','The final seven days of starts are excluded in each period. Each rule and duration holds one position per asset. All-signal figures allow overlap and are not portfolio returns.')}</p>
 <p>{tr('อย่างน้อย 50 เทรดใน 20 วันขึ้นไป สุ่มช่วง 14 วันพร้อมกันทุกเหรียญ 20,000 ครั้ง ปรับสำหรับ 270 การเปรียบเทียบ ช่วงข้อมูลเคยใช้วิจัยแล้ว','Minimum 50 trades on at least 20 days. 20,000 paired 14-day block draws adjusted for 270 comparisons. Histories were previously studied.')}</p>
 </details></section></main>
}
