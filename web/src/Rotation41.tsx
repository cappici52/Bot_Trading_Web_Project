import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Base={net:number;cost:number;dd:number;cash:number;turnover:number}
type Series=Base&{stress:number;months:number[]}
type Candidate=Series&{period:string;k:number;controls:{relative:Base;trend:Base};lower:number[];passes:boolean;
 journal:{at:number;coins:string[];cash:number;allowed:boolean;traded:number}[]}
type Study={start:number;end:number;universe:string[];refs:Series[];rows:Candidate[]}
const day=(t:number)=>new Date(t).toISOString().slice(0,10)
const coin=(s:string)=>s.slice(0,-4)

export default function Rotation41(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Study|null>(),[period,change]=useState('weekly'),[k,pick]=useState(2)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/rotation41',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(d=>{if(!c.signal.aborted)set(d)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const opts=data?.rows.filter(r=>r.period===period)
 const row=opts?.find(r=>r.k===k)
 const pct=(v:number)=>f(v*100,2)+'%'
 const ret=(v:number)=><span className={v<0?'text-red-400':'h-up'}>{pct(v)}</span>
 const head=(a:string[])=><thead><tr>{a.map(s=><th key={s}>{s}</th>)}</tr></thead>
 const names:Record<string,string>={weekly:tr('รายสัปดาห์','Weekly'),monthly:tr('รายเดือน','Monthly')}
 const btn=(active:boolean)=>'border rounded-md px-3 py-2 '+(active?'h-up bg-teal-950':'border-slate-700')
 const basket=tr('ถือครบ 40 เหรียญ','Hold all 40'),dd=tr('ลดลงสูงสุด','Max DD'),cash=tr('เงินสดเฉลี่ย','Avg cash')
 const control=tr('ตามอันดับ','Rank only'),gate=tr('กรองด้วย BTC','BTC filter'),main=tr('กรองและลดการสลับ','Filter + buffer')
 const cost=tr('ต้นทุน USDT','Costs USDT')
 function chart(series:Series[]){
  const colors=['#5eead4','#fbbf24','#94a3b8']
  const top=Math.ceil(Math.max(...series.flatMap(s=>s.months))/5000)*5000
  return <svg className="w-full" viewBox="0 0 800 195" role="img" aria-label={tr('มูลค่าพอร์ตรายเดือนเป็น USDT','Monthly values in USDT')}>
   {[0,.5,1].map(v=><g key={v}><text x="0" y={164-145*v} fill="#9eb2bf" fontSize="13">{f(top*v,0)}</text>
    <line x1="64" x2="790" y1={160-145*v} y2={160-145*v} stroke="#29404c"/></g>)}
   {series.map((s,i)=><polyline key={i} fill="none" stroke={colors[i]} strokeWidth="2.5" strokeDasharray={i===2?'5 3':undefined}
    points={s.months.map((v,n)=>(64+726*n/(s.months.length-1))+','+(160-145*v/top)).join(' ')}/>)}
   {[0,8,16,24,31].map(m=><text key={m} x={64+726*m/31} y="186" textAnchor={m===31?'end':'middle'} fontSize="13" fill="#9eb2bf">{day(Date.UTC(2021,10+m,1)).slice(0,7)}</text>)}
  </svg>
 }
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">RESEARCH · 41</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('คัดเหรียญเทียบ BTC','Rotation vs BTC')}</h1>
 <p>{tr('ย้อนหลัง · พอร์ตละ 10,000 USDT · ไม่มีคำสั่งซื้อขาย','Historical · 10,000 USDT per portfolio · No orders')}</p></div>
 {data&&<span>{day(data.start)} → {day(data.end)} UTC</span>}</div>
 {!data||!row||!opts?<p>{data===null?tr('รายงานไม่พร้อม','Unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <div className="desk-row flex-wrap">{Object.keys(names).map(p=><button key={p} aria-pressed={period===p} className={btn(period===p)} onClick={()=>change(p)}>{names[p]}</button>)}
 <strong className="ms-auto">{row.passes?tr('ผ่านเกณฑ์วิจัย','Research screen passed'):tr('ยังไม่ผ่านเกณฑ์วิจัย','Research screen not passed')}</strong></div>
 <p className="hint py-2">{tr('เลือกจำนวนเหรียญในตารางเพื่อดูผลของพอร์ตที่กรองด้วย BTC และลดการสลับ','Select a size to inspect the BTC filter with rank buffer.')}</p>
 <div className="table-scroll"><table>{head([tr('จำนวนสูงสุด','Max coins'),control,gate,main,dd,cash,cost,tr('สุทธิเมื่อต้นทุน +50%','Net at +50% costs')])}
 <tbody>{opts.map(r=><tr key={r.k}><td><button className={btn(k===r.k)} aria-pressed={k===r.k} onClick={()=>pick(r.k)}>Top {r.k}</button></td>
 <td>{ret(r.controls.relative.net)}</td><td>{ret(r.controls.trend.net)}</td><td>{ret(r.net)}</td><td>{pct(r.dd)}</td><td>{pct(r.cash)}</td><td>{f(r.cost,2)}</td><td>{ret(r.stress)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('สามคอลัมน์แรกหลังจำนวนเหรียญแสดงผลตอบแทนสุทธิคนละกฎ คอลัมน์ถัดไปวัดเฉพาะกฎที่สาม','The first three returns compare different rules. Remaining metrics describe the third rule only.')}</p>
 <div className="desk-row flex-wrap py-3"><strong className="text-teal-300">{names[period]} · Top {k} {pct(row.net)}</strong>
 <span className="text-amber-400">BTC {pct(data.refs[0].net)}</span><span className="text-slate-400">{basket} {pct(data.refs[1].net)}</span></div>
 {chart([row,...data.refs])}
 <p>{tr('การลดลงสูงสุดของพอร์ตอ้างอิง','Benchmark drawdowns')} · BTC {pct(data.refs[0].dd)} · {basket} {pct(data.refs[1].dd)}</p>
 <p>{tr('มูลค่าซื้อขายสะสมเทียบทุนเริ่มต้น ก่อนและหลังใช้กฎลดการสลับ','Turnover / initial capital before and after the buffer')} · {f(row.controls.trend.turnover,2)}× → {f(row.turnover,2)}×</p>
 <p className="hint">{tr('ขอบล่างของผลตอบแทนสัมพัทธ์หลังปรับการทดสอบหลายครั้ง ต้องสูงกว่าศูนย์ทั้งคู่','Adjusted lower bounds on relative growth must both exceed zero')} · BTC {pct(row.lower[0])} · {basket} {pct(row.lower[1])}</p>
 </section>
 <section className="panel panel-pad">
 <h2>{tr('ประวัติพอร์ตจำลอง','Simulated holdings history')} · {names[period]} · Top {k}</h2>
 <div className="table-scroll" style={{maxHeight:290}}><table>{head(['UTC',tr('เหรียญหลังปรับ','Holdings'),tr('เงินสด','Cash'),tr('มูลค่าซื้อขาย USDT','Traded USDT')])}
 <tbody>{[...row.journal].reverse().map(j=><tr key={j.at}><td>{day(j.at)}</td><td>{j.coins.length?j.coins.map(coin).join(' · '):j.allowed?tr('ไม่มีเหรียญผ่าน','None eligible'):tr('พักเงินสดตาม BTC','BTC filter off')}</td><td>{pct(j.cash)}</td><td>{f(j.traded,2)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('แสดงวันปรับพอร์ตในอดีต ขายทั้งหมดเมื่อสิ้นสุดการทดสอบ','Historical rebalance dates only. All positions liquidated at the end.')}</p></section>
 <section className="panel panel-pad"><h2>{tr('กติกาและข้อจำกัด','Rules and limitations')}</h2>
 <p>{tr('เลือกเหรียญที่ผล 90 วันเป็นบวกและชนะ BTC ค่ากลางมูลค่าซื้อขาย 30 วันอย่างน้อย 1 ล้าน USDT ต่อวัน เว้นหนึ่งวันเต็มก่อนปรับวันจันทร์หรือวันที่ 1','Positive 90-day return above BTC, 30-day median turnover at least 1M USDT per day. One full day lag before Monday or month-start opens.')}</p>
 <p>{tr('กฎที่สองพักเงินสดเมื่อ BTC ไม่เหนือ SMA 200 วัน กฎที่สามเก็บเหรียญเดิมได้ถึงอันดับที่เลือกบวกสอง หากยังผ่านเงื่อนไข ต้นทุน 0.15% ต่อขา','Second rule holds cash unless BTC exceeds its 200-day average. Third retains eligible holdings up to two ranks below the cutoff. Costs 0.15% per side.')}</p>
 <p className="hint">{tr('ใช้ชุดวิจัยเดิม 40 เหรียญ มีอคติจากการเลือกเหรียญและช่วงเวลา ผลย้อนหลังไม่รับประกันกำไร','Previously studied 40-asset sample. Selection and period bias apply. Past results do not guarantee profit.')}</p>
 <details><summary>{tr('รายชื่อเหรียญ','Universe')}</summary><p>{data.universe.map(coin).join(' · ')}</p></details></section>
 </>}
 </main>
}
