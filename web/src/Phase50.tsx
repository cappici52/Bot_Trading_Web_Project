import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Stats={net:number;dd:number;stress:number;worst:number|null;up:number|null;down:number|null;costs:number;exposure?:number;trades?:number}
type Day={state:string;weight:number;change:number;nav:number;daily:number;cost:number}
type Panel={start:number;n:number;total:number;series:(Day|null)[];groups:Record<string,{n:number;mean:number|null;btc:number|null}>;stats:Record<string,Stats>;paths:Record<string,(number|null)[]>}
type Report={early:Panel;late:Panel;rules:{capital:number;targets:Record<string,number>;band:number;step:number}}

export default function Phase50(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,select]=useState<'early'|'late'>('late')
 const [cursor,move]=useState<number|null>(null)
 const [weights,toggle]=useState(false)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase50',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x?:number|null,n=2)=>x==null?'—':f(x*100,n)+'%'
 const periods={early:'01 Jul 2022 – 30 Jun 2024',late:'01 Jul 2024 – 31 Jul 2025'}
 const names:Record<string,string>={dynamic:tr('ปรับอัตโนมัติ','Dynamic'),100:tr('ถือ BTC','Hold BTC'),70:tr('ถือ 70% + กฎ 14 วัน 30%','70% BTC + 30% trend'),cash:tr('ถือ 70% + เงินสด 30%','70% BTC + 30% cash')}
 const states:Record<string,string>={strong:tr('ขาขึ้นแข็งแรง','Strong uptrend'),fading:tr('ขาขึ้นอ่อนแรง','Fading uptrend'),sideways:tr('แกว่งตัว','Sideways'),down:tr('ขาลง','Downtrend'),recovery:tr('เริ่มฟื้น','Recovery')}
 const signs:Record<string,string>={strong:'+ + +',fading:'+ − + / − + +',sideways:'− + − / − − +',down:'− − −',recovery:'+ − − / + + −'}
 const keys=['dynamic','100','70','cash']
 const colors=['#5eead4','#60a5fa','#fbbf24','#c4b5fd']
 const r=report?.[period]
 const stats=r?.stats.dynamic
 const at=cursor??(r?.total??1)-1
 const day=r?.series[at]
 const targets=report?.rules.targets??{}
 const lines=r?weights?[r.series.map(s=>s?.weight??null),r.series.map(s=>s?targets[s.state]:null)]:
  [r.series.map(s=>s?.nav??null),...keys.slice(1).map(k=>r.paths[k])]:[]
 const values=lines.flat().filter((v):v is number=>v!=null)
 const low=weights?0:Math.floor(Math.min(10000,...values)/1000)*1000
 const high=weights?1:Math.ceil(Math.max(11000,...values)/1000)*1000
 const x=(i:number)=>1000*i/Math.max(1,(r?.total??1)-1)
 const y=(v:number)=>196-192*(v-low)/(high-low)
 const date=(i:number)=>new Date((r?.start??0)+i*86400000).toISOString().slice(0,10)
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const button=(active:boolean)=>active?'!text-emerald-300 !border-emerald-400 !bg-emerald-950':''
 const axis=(v:number)=>weights?pct(v,0):f(v,0)
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">BTC / USDT · 50</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('ปรับสัดส่วน BTC ตามตลาด','Dynamic BTC allocation')}</h1>
 <p>{tr('ทดสอบย้อนหลัง · ทุนจำลอง 10,000 USDT · ไม่มีคำสั่งซื้อขาย','Historical replay · 10,000 USDT simulated balance · No orders')}</p></div></div>
 <div className="flex flex-wrap mb-4 gap-2">{(['early','late'] as const).map(k=><button key={k} aria-pressed={period===k} className={button(period===k)} onClick={()=>{select(k);move(null)}}>{periods[k]}</button>)}</div>
 {!r||!stats||!report?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad"><h2>{names.dynamic} · {r.n} / {r.total} {tr('วัน','days')}</h2>
 <div className="grid gap-3 my-4 grid-cols-2 lg:grid-cols-4">
 {[[tr('ผลตอบแทนสุทธิ','Net return'),pct(stats.net)],[tr('ลดลงสูงสุด','Max drawdown'),pct(stats.dd)],[tr('ถือ BTC เฉลี่ย','Average BTC weight'),pct(stats.exposure)],[tr('ครั้งที่ซื้อหรือขาย','Buys and sells'),String(stats.trades)]].map(([name,v])=><div key={name} className="p-3 rounded-lg border border-slate-700"><div>{name}</div><strong className="block text-xl mt-2">{v}</strong></div>)}</div>
 <div className="flex flex-wrap gap-2">{[tr('มูลค่าปลายรอบ USDT','Closing value USDT'),tr('สัดส่วน BTC','BTC weight')].map((v,i)=><button key={v} aria-pressed={weights===!!i} className={button(weights===!!i)} onClick={()=>toggle(!!i)}>{v}</button>)}</div>
 <div className="my-3 flex gap-x-4 gap-y-2 flex-wrap">{lines.map((line,i)=><span key={i} style={{color:colors[i]}}>{weights?[tr('หลังปรับ','Actual'),tr('เป้าหมาย','Target')][i]:names[keys[i]]} · {line[at]==null?'—':weights?pct(line[at]):f(line[at],2)}</span>)}</div>
 <div className="flex gap-2">
 <div className="flex flex-col justify-between text-xs text-slate-400">{[high,(high+low)/2,low].map(v=><span key={v}>{axis(v)}</span>)}</div>
 <div className="flex-1 min-w-0"><svg viewBox="0 0 1000 200" preserveAspectRatio="none" className="w-full h-52" role="img" aria-label={tr('ผลรายวัน','Daily results')} onPointerMove={e=>{const b=e.currentTarget.getBoundingClientRect();move(Math.max(0,Math.min(r.total-1,Math.round((e.clientX-b.left)*(r.total-1)/b.width))))}}>
 {[4,100,196].map(h=><path key={h} d={'M0 '+h+'H1000'} stroke="#334155"/>)}
 {lines.map((path,i)=><path key={i} d={path.map((v,j)=>v==null?'':(j===0||path[j-1]==null?'M':'L')+x(j)+' '+y(v)).join(' ')} stroke={colors[i]} strokeWidth={i===0?2.4:1.4} strokeDasharray={weights&&i?'4 3':undefined} vectorEffect="non-scaling-stroke" fill="none"/>)}
 <path d={'M'+x(at)+' 0V200'} stroke="#94a3b8" strokeDasharray="4 4"/>
 </svg></div></div>
 <input className="w-full accent-emerald-400" type="range" aria-label={tr('วันที่ตัดสินใจ','Decision date')} min={0} max={r.total-1} value={at} onChange={e=>move(Number(e.target.value))}/>
 <div className="flex justify-between text-xs"><span>{date(0)}</span><span>{date(r.total-1)}</span></div>
 <p className="mt-3"><strong>{date(at)}</strong> · {day?<>{states[day.state]} · {tr('เป้าหมาย','Target')} {pct(targets[day.state],0)} · {tr('หลังปรับ','Actual')} {pct(day.weight)} · {Math.abs(day.change)<.005?tr('ไม่ปรับ','Unchanged'):(day.change>0?tr('ซื้อ','Buy'):tr('ขาย','Sell'))+' '+f(Math.abs(day.change),2)+' USDT'} · {tr('ผลรอบนี้','Return')} {pct(day.daily)}</>:tr('ข้อมูลขาด','Missing data')}</p>
 <p className="hint">{tr('วันที่บนกราฟคือวันตัดสินใจ 19:00 น. ไทย มูลค่าปลายรอบวัดอีก 24 ชม. ปิดสถานะเมื่อจบช่วงข้อมูลต่อเนื่อง','Dates mark decisions at 12:00 UTC. Closing values follow 24 hours later. Positions close at each segment end.')}</p></section>
 <section className="panel panel-pad"><h2>{tr('ผลตอบแทนและความเสี่ยง','Performance and risk')}</h2>
 <div className="table-scroll"><table>{head([tr('พอร์ต','Portfolio'),tr('สุทธิ','Net'),tr('ลดลงสูงสุด','Max drawdown'),tr('30 วันแย่สุด','Worst 30 days'),tr('ต้นทุน USDT','Costs USDT'),tr('สุทธิเมื่อต้นทุน ×1.5','Net at 1.5× costs'),tr('วันขึ้น','Up capture'),tr('วันลง','Down capture')])}
 <tbody>{keys.map(k=>{const a=r.stats[k];return <tr key={k} className={k==='dynamic'?'bg-emerald-950':''}><td>{names[k]}</td><td>{pct(a.net)}</td><td>{pct(a.dd)}</td><td>{pct(a.worst)}</td><td>{f(a.costs,2)}</td><td>{pct(a.stress)}</td><td>{pct(a.up)}</td><td>{pct(a.down)}</td></tr>})}</tbody></table></div>
 <p className="hint">{tr('ต้นทุน 0.15% ของยอดที่ซื้อหรือขาย ทดสอบซ้ำที่ 0.225% วันขึ้นและลงเทียบผลรวมรายวันกับพอร์ตถือ BTC ในวันเดียวกัน','Costs are 0.15% of traded value, stressed at 0.225%. Capture uses summed daily returns on matching BTC up and down days.')}</p></section>
 <section className="panel panel-pad"><h2>{tr('ผลเฉลี่ยรายวันตามสภาวะตลาด','Mean daily results by regime')}</h2>
 <div className="table-scroll"><table>{head([tr('สภาวะ','Regime'),tr('7 / 14 / 28 วัน','7 / 14 / 28 days'),tr('เป้าหมาย BTC','Target BTC'),tr('วัน','Days'),names.dynamic,names['100']])}
 <tbody>{Object.entries(r.groups).map(([k,g])=><tr key={k}><td>{states[k]}</td><td>{signs[k]}</td><td>{pct(targets[k],0)}</td><td>{g.n}</td><td>{pct(g.mean,3)}</td><td>{pct(g.btc,3)}</td></tr>)}</tbody></table></div>
 <p>{tr('เครื่องหมาย + คือผลตอบแทนบวก ส่วน − รวมศูนย์ด้วย ปรับสูงสุดวันละ 25 จุดเปอร์เซ็นต์ งดปรับเมื่อห่างเป้าน้อยกว่า 5 จุด ยกเว้นขาลงให้ออกเป็นเงินสดทั้งหมด','+ indicates a positive return. − includes zero. Adjust up to 25 percentage points daily and ignore gaps under 5 points. Downtrends override both limits and move fully to cash.')}</p>
 <p className="gold">{tr('ข้อมูลย้อนหลังชุดเดิม ผลเหล่านี้ยังยืนยันผลในอนาคตไม่ได้','Reused historical data. Future performance remains unknown.')}</p></section>
 </>}
 </main>
}
