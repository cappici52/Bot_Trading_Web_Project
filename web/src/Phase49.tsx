import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Stats={weight:number;cash:boolean;costs:number;ending:number;net:number;stress:number;dd:number;worst:number|null;up:number|null;down:number|null}
type Panel={start:number;n:number;total:number;stats:Record<string,Stats>;paths:Record<string,(number|null)[]>}
type Report={early:Panel;late:Panel;weights:number[];primary:number;capital:number}

export default function Phase49(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,select]=useState<'early'|'late'>('late')
 const [choice,choose]=useState('70')
 const [cursor,move]=useState<number|null>(null)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase49',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then((r:Report)=>{if(!c.signal.aborted){choose(String(r.primary));set(r)}}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x:number|null)=>x==null?'—':f(x*100,2)+'%'
 const periods={early:'01 Jul 2022 – 30 Jun 2024',late:'01 Jul 2024 – 31 Jul 2025'}
 const r=report?.[period]
 const s=r?.stats[choice]
 const label=(key:string)=>key==='cash'?tr('BTC 70% + เงินสด 30%','BTC 70% + cash 30%'):key==='100'?tr('ถือ BTC 100%','Hold BTC 100%'):key==='0'?tr('กฎ 14 วัน 100%','14-day rule 100%'):key+' / '+(100-Number(key))
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const keys=report?[...report.weights.map(String),'cash']:[]
 const lines=[...new Set([choice,'100','cash'])]
 const colors=['#5eead4','#60a5fa','#fbbf24']
 const paths=r&&report?lines.map(k=>[report.capital,...r.paths[k]]):[]
 const values=paths.flat().filter((v):v is number=>v!=null)
 const low=Math.floor(Math.min(...values)/1000)*1000
 const high=Math.ceil(Math.max(...values)/1000)*1000
 const x=(i:number)=>1000*i/(r?.total||1)
 const y=(v:number)=>195-190*(v-low)/Math.max(1,high-low)
 const at=cursor??r?.total??0
 const date=(i:number)=>new Date((r?.start??0)+i*86400000).toISOString().slice(0,10)
 const button=(active:boolean)=>active?'!text-emerald-300 !border-emerald-400 !bg-emerald-950':''
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">BTC / USDT · 49</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('พอร์ตผสม BTC','BTC portfolio allocations')}</h1>
 <p>{tr('สัดส่วนเริ่มต้น · ซื้อแล้วถือ / เทรดตามแนวโน้ม 14 วัน · ไม่ปรับสมดุล','Initial split · Buy and hold / 14-day trend strategy · No rebalancing')}</p></div></div>
 <div className="flex flex-wrap mb-4 gap-2">{(['early','late'] as const).map(k=><button key={k} aria-pressed={period===k} className={button(period===k)} onClick={()=>{select(k);move(null)}}>{periods[k]}</button>)}</div>
 {!r||!s||!report?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{tr('เลือกสัดส่วนเพื่อเทียบผล','Select an allocation')}</h2>
 <div className="flex flex-wrap my-3 gap-2">{keys.map(k=><button key={k} className={button(choice===k)} aria-pressed={choice===k} onClick={()=>choose(k)}>{label(k)}</button>)}</div>
 <p>{tr('ซื้อแล้วถือ','Buy and hold')} {f(s.weight*report.capital/100,0)} USDT · {s.cash?tr('เงินสด','Cash'):tr('กฎ 14 วัน','14-day rule')} {f((100-s.weight)*report.capital/100,0)} USDT</p>
 <div className="grid gap-3 my-4 grid-cols-2 lg:grid-cols-4">
 {[[tr('มูลค่าสุดท้าย USDT','Final USDT'),f(report.capital*(1+s.net),2)],[tr('ผลตอบแทนสุทธิ','Net return'),pct(s.net)],[tr('ลดลงสูงสุด','Max drawdown'),pct(s.dd)],[tr('สัดส่วนซื้อแล้วถือ ณ สิ้นงวด','Ending core share'),pct(s.ending)]].map(([name,v])=><div key={name} className="p-3 rounded-lg border border-slate-700"><div>{name}</div><strong className="block text-xl mt-2">{v}</strong></div>)}</div>
 <h2>{tr('มูลค่าพอร์ตตลอดช่วง · USDT','Portfolio value · USDT')}</h2>
 <div className="my-2 flex gap-x-5 gap-y-2 flex-wrap"><strong>{date(at)}</strong>{lines.map((k,i)=><span key={k} style={{color:colors[i]}}>{label(k)} · {paths[i][at]==null?'—':f(paths[i][at]!,2)}</span>)}</div>
 <div className="flex gap-2">
 <div className="flex flex-col justify-between text-xs text-slate-400">{[high,(high+low)/2,low].map(v=><span key={v}>{f(v,0)}</span>)}</div>
 <div className="flex-1 min-w-0"><svg viewBox="0 0 1000 200" preserveAspectRatio="none" className="w-full h-52" role="img" aria-label={tr('กราฟมูลค่าพอร์ตแต่ละวัน','Daily portfolio value')} onPointerMove={e=>{const b=e.currentTarget.getBoundingClientRect();move(Math.max(0,Math.min(r.total,Math.round((e.clientX-b.left)*r.total/b.width))))}}>
 {[5,100,195].map(h=><path key={h} d={'M0 '+h+'H1000'} stroke="#334155"/>)}
 {paths.map((path,i)=><path key={lines[i]} d={path.map((v,j)=>v==null?'':(j===0||path[j-1]==null?'M':'L')+x(j)+' '+y(v)).join(' ')} stroke={colors[i]} strokeWidth={i===0?2.5:1.6} vectorEffect="non-scaling-stroke" fill="none"/>)}
 <path d={'M'+x(at)+' 0V200'} stroke="#94a3b8" strokeDasharray="4 4"/>
 </svg></div></div>
 <input className="w-full accent-emerald-400" type="range" aria-label={tr('วันที่บนกราฟ','Chart date')} min={0} max={r.total} value={at} onChange={e=>move(Number(e.target.value))}/>
 <div className="flex justify-between text-xs"><span>{date(0)}</span><span>{date(r.total)}</span></div>
 <p className="hint">{tr('ข้อมูลครบ','Matched days')} {r.n} / {r.total} · {tr('เว้นช่องว่างเมื่อข้อมูลขาด ปิดสถานะที่ปลายช่วงข้อมูลต่อเนื่อง','Gaps interrupt the curves. Positions close at each continuous segment end.')}</p>
 </section>
 <section className="panel panel-pad"><h2>{tr('ผลหลังหักต้นทุนและความเสี่ยง','Net results and risk')}</h2>
 <div className="table-scroll"><table>{head([tr('สัดส่วน','Split'),tr('สุทธิ','Net'),tr('ลดลงสูงสุด','Max drawdown'),tr('30 วันแย่สุด','Worst 30 days'),tr('ต้นทุน USDT','Costs USDT'),tr('สุทธิเมื่อต้นทุน ×1.5','Net at 1.5× costs'),tr('วันขึ้น','Up capture'),tr('วันลง','Down capture')])}
 <tbody>{keys.map(k=>{const a=r.stats[k];return <tr key={k} className={choice===k?'bg-emerald-950':''}><td>{label(k)}</td><td>{pct(a.net)}</td><td>{pct(a.dd)}</td><td>{pct(a.worst)}</td><td>{f(a.costs,2)}</td><td>{pct(a.stress)}</td><td>{pct(a.up)}</td><td>{pct(a.down)}</td></tr>})}</tbody></table></div>
 <p className="hint">{tr('วันขึ้นและวันลงเทียบผลรวมผลตอบแทนรายวันกับพอร์ตถือ BTC ล้วนในวันเดียวกัน วันลงค่ายิ่งต่ำยิ่งเสียหายน้อย','Capture compares summed returns on the same up or down days of the BTC benchmark. Lower down capture means smaller losses.')}</p>
 <p>{tr('แต่ละส่วนทบต้นแยกกัน กฎ 14 วันใช้สัญญาณเข้า Phase 46 ขายเมื่อผลตอบแทน 14 วันไม่เป็นบวก เงินสดได้ 0% คิดต้นทุนขาละ 0.15% หรือ 0.225% เมื่อทดสอบต้นทุนสูง','Each sleeve compounds separately. Phase 46 entries exit on a nonpositive 14-day return. Cash earns zero. Costs are 0.15% per side or 0.225% under stress.')}</p>
 <p className="gold">{tr('ใช้ข้อมูลย้อนหลังที่เคยศึกษาแล้ว ไม่มีการส่งคำสั่งซื้อขาย ผลในอนาคตยังไม่ทราบ','Reused historical data. No orders. Future performance is unknown.')}</p>
 </section></>}
 </main>
}
