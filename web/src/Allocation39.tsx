import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Base={key:string;net:number;dd:number;stress:number;costs:number;sharpe:number|null}
type Policy=Base&{months:Record<string,number>;orders:number;exposure:number;early:number;late:number;verdict:string}
type Example=Base&{count:number;wins:number;reasons:Record<string,number>}
type Group<T>={start:number;end:number;rows:T[]}
type Study={daily:Group<Policy>&{split:number};five:Group<Example>}
const date=(t:number)=>new Date(t).toISOString().slice(0,10)

export default function Allocation39(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [study,set]=useState<Study|null>(),[key,pick]=useState('trend')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/allocation39',{signal:c.signal,cache:'no-store'}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(x=>{if(!c.signal.aborted)set(x)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const names:Record<string,string>={hold:tr('ซื้อแล้วถือ','Buy and hold'),half:tr('เริ่มด้วยเงินสด 50%','Start with 50% cash'),
  trend:'SMA 50 / 150',channel:tr('ทะลุกรอบ 90 / 45 วัน','90 / 45 day breakout'),ladder:tr('ปรับตาม SMA 3 เส้น','Three SMA tiers'),
  sample:'SampleStrategy',community:'Strategy001',reference:tr('เกณฑ์เทียบ','Benchmark'),ahead:tr('ชนะทั้งสองต้นทุน','Ahead at both costs'),
  defensive:tr('ผ่านเกณฑ์ลดความเสี่ยง','Defensive pass'),below:tr('ไม่ผ่าน','Below criteria')}
 const details:Record<string,string>={
  half:tr('แบ่งครึ่งเป็นเหรียญกับเงินสดตอนเปิดพอร์ต แล้วปล่อยให้สัดส่วนเปลี่ยนตามราคา','Start half in crypto and leave the weights to drift.'),
  trend:tr('ทุกวันจันทร์ ถือเหรียญเมื่อค่าเฉลี่ย 50 วันสูงกว่า 150 วัน นอกนั้นถือเงินสด','Each Monday hold crypto if the 50-day average exceeds the 150-day average, otherwise hold cash.'),
  channel:tr('เข้าหลังราคาปิดสูงกว่าราคาปิดสูงสุด 90 วันก่อนหน้า ออกเมื่อต่ำกว่าราคาปิดต่ำสุด 45 วันก่อนหน้า','Enter above the prior 90 closing prices and exit below the prior 45 closes.'),
  ladder:tr('ทุกวันจันทร์ เพิ่มเป้าถือเหรียญหนึ่งในสามต่อเส้นที่ราคาปิดอยู่เหนือ SMA 60, 120 และ 180 วัน','Each Monday target one third per moving average below the close across 60, 120 and 180 days.')}
 const pct=(v:number)=>f(v*100,2)+'%'
 const result=(v:number)=><span className={v<0?'text-red-400':'h-up'}>{pct(v)}</span>
 const header=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const daily=study?.daily,five=study?.five
 const chosen=daily?.rows.find(x=>x.key===key)
 const bench=daily?.rows[0]
 const net=tr('ผลตอบแทนสุทธิ','Net return'),dd=tr('ลดลงสูงสุด','Max DD'),stress=tr('ผลเมื่อต้นทุน +50%','Return at +50% costs')
 function graph(a:Policy,b:Policy){
  const lines=[a,b].map(r=>[10000,...Object.values(r.months)])
  const top=Math.ceil(Math.max(...lines.flat())/5000)*5000
  return <svg viewBox="0 0 800 192" role="img" aria-label={tr('มูลค่าพอร์ตสิ้นเดือน','Month-end equity')} className="w-full">
   {[0,.5,1].map(v=><g key={v}><text x="0" y={164-145*v} fill="#9eb2bf" fontSize="13">{f(top*v,0)}</text>
    <line x1="64" x2="790" y1={160-145*v} y2={160-145*v} stroke="#29404c"/></g>)}
   {lines.map((line,i)=><polyline key={i} fill="none" stroke={i?'#5eead4':'#fbbf24'} strokeWidth="2.5"
    points={line.map((v,n)=>(64+726*n/(line.length-1))+','+(160-145*v/top)).join(' ')}/>)}
   {Object.keys(a.months).map((m,i)=>i%12===0?<text key={m} x={64+726*(i+1)/(lines[0].length-1)} y="186" textAnchor="end" fontSize="12" fill="#9eb2bf">{m}</text>:null)}
  </svg>
 }
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">RESEARCH · 39</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('ถือเหรียญหรือเงินสด','Crypto vs cash')}</h1>
 <p>{tr('ข้อมูลย้อนหลัง · ทุน 10,000 USDT ต่อพอร์ต · ไม่มีคำสั่งซื้อขาย','Historical study · 10,000 USDT per portfolio · No orders')}</p></div></div>
 {!daily||!five||!bench||!chosen?<p>{study===null?tr('ผลยังไม่พร้อม','Results unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <div className="desk-row flex-wrap"><h2>{tr('สัดส่วนระยะกลางและยาว','Medium and long-term allocation')}</h2>
 <span className="hint ms-auto">BTC · ETH · SOL · BNB &nbsp; {date(daily.start)} → {date(daily.end-1)} UTC</span></div>
 <p>{tr('เปรียบเทียบมูลค่าสิ้นเดือน','Compare month-end equity')} · USDT</p>
 <div className="desk-row flex-wrap py-2">{daily.rows.slice(1).map(r=><button key={r.key} onClick={()=>pick(r.key)}
 className={'border rounded-md px-3 py-2 '+(r.key===key?'h-up bg-teal-950':'border-slate-700')} aria-pressed={r.key===key}>{names[r.key]}</button>)}</div>
 <p>{details[key]}</p>
 <div className="desk-row flex-wrap py-2"><strong className="text-amber-400">{names.hold} · {pct(bench.net)}</strong>
 <strong className="text-teal-300">{names[key]} · {pct(chosen.net)}</strong></div>
 {graph(bench,chosen)}
 <div className="table-scroll"><table>
 {header([tr('กฎ','Rule'),net,dd,tr('ถือเหรียญเฉลี่ย','Avg invested'),tr('12 เดือนท้าย','Final 12 months'),stress,'Sharpe',tr('ผล','Verdict')])}
 <tbody>{daily.rows.map(r=><tr key={r.key}><td className={r.key===key?'h-up':''}>{names[r.key]}</td><td>{result(r.net)}</td><td>{pct(r.dd)}</td>
 <td>{pct(r.exposure)}</td><td>{result(r.late)}</td><td>{result(r.stress)}</td><td>{r.sharpe==null?'—':f(r.sharpe,2)}</td><td>{names[r.verdict]}</td></tr>)}</tbody>
 </table></div>
 <p>{names[key]} · {chosen.orders} {tr('รายการซื้อขาย','fills')} · {tr('ต้นทุน','Costs')} {f(chosen.costs,2)} USDT</p>
 <p className="hint">{tr('ต้องชนะซื้อแล้วถือทั้งสองระดับต้นทุน หรือผลตอบแทนต่ำกว่าไม่เกิน 5 จุดเปอร์เซ็นต์ทั้งสองระดับและลดการขาดทุนสูงสุดที่ต้นทุนปกติได้อย่างน้อย 20%','Beat hold at both costs, or trail by at most 5 percentage points at both costs with at least 20% lower base drawdown.')}</p>
 </section>
 <section className="panel panel-pad">
 <div className="desk-row flex-wrap"><h2>Freqtrade · 5m</h2><span className="hint ms-auto">BTC · ETH · SOL &nbsp; {date(five.start)} → {date(five.end-1)} UTC</span></div>
 <p>{tr('ใช้กรอบเวลาและเป้ากำไรตามเวลาถือของกลยุทธ์เดิม เปรียบเทียบเฉพาะในตารางนี้','Original timeframe and timed profit targets. Compare only within this table.')}</p>
 <div className="table-scroll"><table>{header([tr('กลยุทธ์','Strategy'),tr('ชนะ / ปิด','Wins / closed'),tr('อัตราชนะ','Win rate'),net,dd,tr('ถึงเป้า','ROI exits'),tr('ตัดขาดทุน','Stops'),tr('ต้นทุน','Costs')+' USDT',stress])}
 <tbody>{five.rows.map(r=><tr key={r.key}><td>{names[r.key]}</td><td>{r.wins} / {r.count}</td><td>{r.key==='hold'||!r.count?'—':pct(r.wins/r.count)}</td>
 <td>{result(r.net)}</td><td>{pct(r.dd)}</td><td>{r.reasons.roi}</td><td>{r.reasons.stop}</td><td>{f(r.costs,2)}</td><td>{result(r.stress)}</td></tr>)}</tbody></table></div>
 <p>{tr('เมื่อถือครบ 60 นาที เป้าสุทธิเหลือ 1% แต่จุดหยุดอยู่ต่ำกว่าราคาเข้า 10% การแพ้ครั้งเดียวจึงอาจลบกำไรหลายครั้ง','After 60 minutes the net target falls to 1% while the stop is 10% below entry. One loss can erase multiple wins.')}</p>
 <p className="hint">{tr('ทั้งสองตารางใช้ระบบจำลองของเรา สัญญาณแท่งปิด ซื้อขายที่เปิดถัดไป ต้นทุน 0.15% ต่อขา วัดการลดลงจากมูลค่าปิดรายวัน ข้อมูลเคยใช้วิจัย ผลย้อนหลังไม่รับประกันกำไร','Both use our simulator, closed signals, next-open orders, 0.15% costs per side and daily close drawdown. Previously researched data. No guarantee of profit.')}</p>
 </section></>}
 </main>
}
