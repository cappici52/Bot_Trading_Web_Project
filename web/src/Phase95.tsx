import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Score={net:number;stress:number;buys:number;final:number;cost:number;dd:number;skipped?:number}
type Rank={name:string;worst:number;stress:number;dd:number;positive:number;buys:number;beats:number;complete:boolean}
type Report={at:number;plan:{capital:number;fee:number;slippage:number;stress:number;controls:string[]};
 panels:Record<string,{start:number;end:number;scores:Record<string,Score>;boundary:number}>;ranking:Rank[]}
const periods=['2024','extra','2025']
const date=(ms:number)=>new Date(ms).toISOString().slice(0,10)

export default function Phase95(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>(),[picked,pick]=useState(''),[stress,toggle]=useState(false)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study95.json',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(set).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const names:Record<string,string>={
  '29-confirmed':tr('BTC ยืนยันสองสัปดาห์','BTC two-week confirmation'),
  '67-rotation':tr('สลับ BTC และ ETH','BTC / ETH rotation'),
  '68-adaptive':tr('ถ่วงน้ำหนักตามความผันผวน','Inverse volatility'),
  '73-stop5':tr('สวิง หยุดขาดทุน 5%','Swing with 5% stop'),
  '74-adaptive':tr('ปรับตามสภาวะตลาด','Market regime'),
  '75-macro':tr('สัปดาห์และวัน','Week and day'),
  '75-full':tr('ครบทุกกรอบเวลา','All timeframes'),
  '78-even':tr('เลื่อนจุดหยุดไปจุดคุ้มทุน','Breakeven stop'),
  '89-stronger':tr('แข็งแรงกว่า BTC','Stronger than BTC'),
  btc:tr('ถือ BTC','BTC hold'),basket:tr('ถือ BTC / ETH / SOL เท่ากัน','Equal BTC / ETH / SOL'),cash:tr('เงินสด','Cash')}
 const pct=(x:number)=>f(x*100,2)+'%'
 const gain=(x:number)=><span className={x<0?'h-down':x>0?'h-up':''}>{x>0?'+':''}{pct(x)}</span>
 const label=(k:string)=>k.includes('-')?'P'+k.split('-')[0]+' · '+names[k]:names[k]
 const head=(cells:string[])=><thead><tr>{cells.map(h=><th key={h}>{h}</th>)}</tr></thead>
 const key=picked||data?.ranking[0].name||''
 const rank=data?.ranking.find(x=>x.name===key)
 const panels=data?periods.map(k=>data.panels[k]):[]
 const period=(p:Report['panels'][string])=>date(p.start)+' – '+date(p.end-1)
 const metric=stress?'stress':'net'
 const home=<header className="desk-row flex-wrap"><strong>PAPER DESK</strong><span className="tag">95 · {tr('ย้อนหลังเท่านั้น','Replay only')}</span>
  <a href={routes[96]}>{tr('สลับตามตลาด','Regime routing')} ↗</a>
  <a href={routes[94]}>{tr('คลังกลยุทธ์','Archive')} ↗</a><a href={routes[92]}>{tr('แผนวันนี้','Daily plans')} ↗</a>
  <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 if(!data||!rank)return <main className="workspace hz meta mx-auto">{home}<p className="my-6">{data===undefined?'…':tr('ยังไม่มีรายงานที่ใช้ได้','Report unavailable')}</p></main>
 const {plan}=data
 return <main className="workspace hz meta mx-auto">
  {home}
  <div className="my-6">
   <h1>{tr('เทียบกลยุทธ์ด้วยต้นทุนเดียวกัน','Strategies under equal costs')}</h1>
   <p className="hint">{tr('เริ่มใหม่ทุกช่วงด้วย','Each window starts with')} {f(plan.capital,0)} USDT · {tr('ค่าธรรมเนียม','Fee')} {pct(plan.fee)} + {tr('ราคาคลาดเคลื่อนต่อขา','slippage per side')} {pct(plan.slippage)} · {time(data.at)}</p>
  </div>
  <section className="panel panel-pad">
   <h2>{label(key)} · {key}</h2>
   <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 my-4">
    {[[tr('ช่วงบวกหลังต้นทุน','Profitable windows'),rank.positive+' / 3'],[tr('ชนะถือ BTC','Beat BTC hold'),rank.beats+' / 3'],
      [tr('แย่สุดเมื่อต้นทุน ×2','Worst at 2× cost'),gain(rank.stress)],[tr('จำนวนครั้งที่ซื้อ','Buy fills'),rank.buys]].map(([title,v])=>
     <div key={String(title)} className="rounded-lg bg-black/25 p-3"><p className="hint">{title}</p><strong className="text-xl">{v}</strong></div>)}
   </div>
   <p className="gold">{tr('ช่วงข้อมูลเหล่านี้เคยใช้วิจัยมาก่อน ยังยืนยันกำไรในอนาคตไม่ได้ ไม่มีการเปลี่ยนแผนสด','Previously studied periods. Future profitability remains unknown. Live plans are unchanged.')}</p>
   <div className="table-scroll"><table>
    {head(['UTC',tr('ซื้อ','Buys'),tr('ต้นทุน','Costs'),tr('ทุนปลายงวด','Final USDT'),tr('สุทธิ','Net'),tr('ต้นทุน ×2','2× cost'),tr('ลดลงสูงสุดรายวัน','Daily drawdown'),tr('ถือ BTC','BTC hold')])}
    <tbody>{panels.map(p=>{
     const s=p.scores[key]
     return <tr key={p.start}><td>{period(p)}</td><td>{s.buys}</td><td>{f(s.cost)}</td><td>{f(s.final)}</td><td>{gain(s.net)}</td><td>{gain(s.stress)}</td><td>{pct(s.dd)}</td><td>{gain(p.scores.btc.net)}</td></tr>
    })}</tbody>
   </table></div>
   <p className="hint">{tr('ต้นทุนและทุนปลายงวดใช้กรณีปกติ จำนวนครั้งซื้อรวมการเพิ่มสัดส่วน จึงอาจซื้อหลายครั้งก่อนขาย','Costs and balances use normal rates. Buys include allocation increases and may precede a single sale.')}</p>
  </section>
  <section className="panel panel-pad mt-4">
   <div className="flex flex-wrap justify-between gap-3"><h2>{tr('เลือกวิธีเพื่อดูผลแต่ละช่วง','Select a strategy to inspect its windows')}</h2>
    <div className="meta-nav"><button aria-pressed={!stress} onClick={()=>toggle(false)}>{tr('ต้นทุนปกติ','Normal cost')}</button>
     <button aria-pressed={stress} onClick={()=>toggle(true)}>{tr('ต้นทุน ×2','2× cost')}</button></div></div>
   <p className="hint my-2">{tr('จัดอันดับจากผลสุทธิช่วงที่แย่ที่สุดเมื่อต้นทุน ×2 ถ้าเท่ากันใช้ช่วงแย่สุดที่ต้นทุนปกติ ปุ่มเปลี่ยนเฉพาะผลที่แสดง','Ranked by worst 2× cost return, then worst normal return. The toggle changes displayed returns only.')}</p>
   <div className="table-scroll"><table>
    {head(['#',tr('กลยุทธ์','Strategy'),...panels.map(period),tr('แย่สุด','Worst')])}
    <tbody>{[...data.ranking.map(x=>x.name),...plan.controls].map((k,i)=>{
     const r=data.ranking[i],returns=panels.map(p=>p.scores[k][metric])
     return <tr key={k} className={k===key?'bg-teal-400/10':''}>
      <td>{r?.complete?i+1:'—'}</td><td>{r?<button aria-pressed={k===key} className={k===key?'h-up':'underline'} onClick={()=>pick(k)}>{k===key?'✓ ':''}{label(k)}</button>:label(k)}</td>
      {returns.map((x,j)=><td key={j}>{gain(x)}</td>)}<td>{gain(Math.min(...returns))}</td></tr>
    })}</tbody>
   </table></div>
   <p className="hint mt-3">{tr('ใช้แท่งปิด Binance Spot 1 นาที รักษาสัดส่วนทุนเดิมแต่ละกฎ วัดการลดลงจากจุดสูงสุดด้วยยอดสิ้นวัน ปิดทุกสถานะก่อนเริ่มช่วงใหม่ ห้ามบวกผลตอบแทนข้ามช่วง','Binance Spot 1m history with original sizing. Drawdown uses daily closing equity. Each window ends flat. Do not add window returns.')}</p>
   <p className="hint">{tr('Phase 89 ทดสอบจากแผนย้อนหลังโดยไม่มีการยืนยันข่าวและสมุดคำสั่งสด','Phase 89 uses archived entries without live news or order book confirmation.')} · {tr('ปิดเมื่อสิ้นช่วง','Boundary exits')} {panels.reduce((a,p)=>a+p.boundary,0)} · {tr('ข้ามเพราะทุนหรือสถานะซ้อน','Skipped for cash or overlap')} {panels.reduce((a,p)=>a+(p.scores['89-stronger'].skipped??0),0)}</p>
  </section>
 </main>
}
