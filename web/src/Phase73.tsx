import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Asset={n:number;wins:number;avg:number|null;win:number|null;loss:number|null;pnl:number;peers:number|null}
type Trade={t:number;symbol:string;exit:number;entry:number;sale:number;why:string;budget:number;pnl:number;cost:number}
type Score={final:number;net:number;dd:number;costs:number;curve:number[];history:Trade[];halves:number[]
 stress:number;cash:number;edge:number;wins:number;assets:Record<string,Asset>;failed:string[]}
type Period={start:number;end:number;btc:number;n:number;dates:number;scores:Record<string,Score>}
type Report={pick:string;passed:string[];panels:Record<string,Period>}

export default function Phase73(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [r,set]=useState<Report|null>()
 const [period,change]=useState('test'),[choice,select]=useState('')
 const [cursor,move]=useState<number|null>(null)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study73.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!r)return <main className="workspace">{r===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</main>
 const periods:Record<string,string>={dev:tr('คัดเลือก 2024','Development 2024'),test:tr('ตรวจซ้ำ 2025','Validation 2025'),q2:'Q2 2022',q4:'Q4 2023'}
 const labels:Record<string,string>={
  hold:tr('ถือครบ 7 วัน','Hold 7 days'),stop3:'SL 3%',stop5:'SL 5%',atr:'SL 3 × ATR',target10:'TP 10%',bracket:'SL 5% + TP 10%',
  trail:tr('เลื่อนจุดหยุด 5%','Trail 5%'),armed:tr('เริ่มเลื่อนเมื่อบวก 5%','Trail after +5%'),
  stop:tr('จุดหยุด','Stop'),target:tr('เป้ากำไร','Target'),time:tr('ครบเวลา','Time limit'),
  count:tr('อย่างน้อย 50 เทรด','≥50 trades'),dates:tr('อย่างน้อย 20 วัน','≥20 dates'),halves:tr('บวกทั้งสองครึ่ง','Positive in both halves'),
  stress:tr('บวกเมื่อต้นทุนสูง','Positive under stress'),dd:tr('ขาดทุนจากยอดสูงสุด ≤30%','Drawdown ≤30%'),
  cash:tr('ขอบล่างเทียบเงินสดบวก','Positive lower bound vs cash'),edge:tr('ขอบล่างเทียบถือครบเป็นบวก','Positive lower bound vs hold')}
 const p=r.panels[period],key=choice||r.pick,v=p.scores[key],base=p.scores.hold
 const date=(t:number)=>new Date(t).toISOString().slice(0,10)
 const pct=(n:number|null)=>n==null?'—':f(n*100,2)+'%'
 const gain=(n:number|null)=> <span className={n==null?'':n>0?'h-up':n<0?'h-down':''}>{pct(n)}</span>
 const head=(a:string[])=><thead><tr>{a.map(s=><th key={s}>{s}</th>)}</tr></thead>
 const last=v.curve.length-1,i=Math.min(last,cursor??last)
 const lo=Math.min(...v.curve,...base.curve)-100,hi=Math.max(...v.curve,...base.curve)+100
 const y=(n:number)=>200*(hi-n)/(hi-lo)
 const points=(a:number[])=>a.map((n,j)=>[900*j/last,y(n)].join(',')).join(' ')
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">73 · {tr('จำลองย้อนหลัง','Backtest')}</span>
 <a className="h-up" href={routes[74]}>{tr('ปรับตามตลาด','Adaptive portfolio')} ↗</a>
 <a className="h-up" href={routes[72]}>{tr('ระยะเวลาถือ','Holding periods')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('พอร์ตสวิง 7 วัน','Seven-day swing portfolio')}</h1>
 <p>{tr('ซื้อช่วงย่อเมื่อปริมาณสูง · ทุนร่วม 10,000 USDT · ไม่มีคำสั่งซื้อขาย','High-volume pullbacks · Shared 10,000 USDT balance · No orders')}</p></div></div>
 <section className="panel panel-pad">
 <h2>{tr('ผ่านสองช่วงหลัก','Passed both primary periods')} · {r.passed.length}/7 {r.passed.map(k=>labels[k]).join(', ')}</h2>
 <p>★ {tr('วิธีขายก่อนครบเวลาที่คัดจากปี 2024 เมื่อต้นทุนสูง','Early exit selected in 2024 at stressed costs')} · {labels[r.pick]}</p>
 <div className="meta-nav my-4">{Object.entries(periods).map(([k,s])=><button key={k} aria-pressed={k===period} onClick={()=>{change(k);move(null)}}>{s}</button>)}</div>
 <p>{date(p.start)} – {date(p.end-1)} UTC · BTC {gain(p.btc)} · {p.n} {tr('เทรด','trades')} · {p.dates} {tr('วันเข้า','entry dates')}</p>
 {period.startsWith('q')&&<p className="gold">{tr('ช่วงเสริมเพื่อเปรียบเทียบตลาด กันสองวันแรกไว้คำนวณสัญญาณ','Additional market check. First two days reserved for signal history.')}</p>}
 <div className="meta-nav my-4">{Object.keys(p.scores).map(k=><button key={k} aria-pressed={k===key} onClick={()=>select(k)}>{k===r.pick?'★ ':''}{labels[k]}</button>)}</div>
 <div className="flex gap-4 flex-wrap"><strong>{date(p.start+i*86400000)} UTC</strong><span className="h-up">{labels[key]} · {f(v.curve[i],2)}</span>
 <span className="gold">{labels.hold} · {f(base.curve[i],2)}</span><span>USDT</span></div>
 <svg role="img" aria-label={tr('มูลค่าพอร์ตรายวัน','Daily portfolio value')} viewBox="0 0 900 210" preserveAspectRatio="none" className="w-full h-52"
 onPointerMove={e=>{const b=e.currentTarget.getBoundingClientRect();move(Math.max(0,Math.round((e.clientX-b.left)/b.width*last)))}} onPointerLeave={()=>move(null)}>
 {[.25,.5,.75].map(t=><line key={t} x1="0" x2="900" y1={200*t} y2={200*t} stroke="#263945"/>)}
 <line x1="0" x2="900" y1={y(10000)} y2={y(10000)} stroke="#94a3b8" strokeDasharray="5 5"/>
 <polyline points={points(base.curve)} fill="none" stroke="#fbbf24" strokeWidth="2"/>
 <polyline points={points(v.curve)} fill="none" stroke="#52e3bf" strokeWidth="2"/>
 <line x1={900*i/last} x2={900*i/last} y1="0" y2="200" stroke="#94a3b8"/></svg>
 <div className="flex justify-between"><span>{date(p.start)}</span><span>{date(p.end)}</span></div>
 <div className="table-scroll mt-4"><table>{head([tr('วิธีขาย','Exit'),tr('ปิดพอร์ต USDT','Final USDT'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','1.5× costs'),tr('ขาดทุนสูงสุด','Max drawdown'),tr('ชนะ','Wins'),tr('ต้นทุน USDT','Costs USDT')])}
 <tbody>{Object.entries(p.scores).map(([k,x])=><tr key={k} className={k===key?'h-selected':''} onClick={()=>select(k)}><td>{labels[k]}</td><td>{f(x.final,2)}</td>
 <td>{gain(x.net)}</td><td>{gain(x.stress)}</td><td>{pct(x.dd)}</td><td>{x.wins}/{p.n}</td><td>{f(x.costs,2)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('กราฟแสดงยอดสิ้นวัน ขาดทุนสูงสุดวัดจากมูลค่าพอร์ตทุกสิ้นนาที','Daily closing balances. Drawdown uses minute-end portfolio values.')}</p></section>
 <section className="panel panel-pad mt-4"><h2>{labels[key]} · {tr('ผลแยกตามเหรียญ','Asset contribution')}</h2>
 <div className="table-scroll"><table>{head([tr('เหรียญ','Asset'),tr('ชนะ','Wins'),tr('เฉลี่ย','Mean'),tr('เฉลี่ยเมื่อชนะ','Avg win'),tr('เฉลี่ยเมื่อแพ้','Avg loss'),tr('กำไร USDT','P&L USDT'),tr('ถือครบ 7 วัน','7d hold'),tr('อีกสองเหรียญ 7 วัน','Other two 7d')])}
 <tbody>{Object.entries(v.assets).map(([s,a])=><tr key={s}><td>{s}</td><td>{a.wins}/{a.n}</td><td>{gain(a.avg)}</td><td>{gain(a.win)}</td><td>{gain(a.loss)}</td><td>{f(a.pnl,2)}</td><td>{gain(base.assets[s].avg)}</td><td>{gain(a.peers)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('สองคอลัมน์สุดท้ายเทียบค่าเฉลี่ยสุทธิต่อครั้งของเหรียญนั้นกับการแบ่งเท่ากันในอีกสองเหรียญที่เวลาเข้าเดียวกัน โดยถือครบ 7 วันทั้งคู่','Last two columns compare mean net returns with an equal split of the other two assets at identical entry times, holding both for seven days.')}</p>
 <p>{tr('ครึ่งแรก / ครึ่งหลัง','First / second half')} · {gain(v.halves[0])} / {gain(v.halves[1])}</p>
 <p>{tr('ขอบล่างเมื่อต้นทุนสูง เทียบเงินสด / ถือครบ','Stressed lower bounds vs cash / hold')} · {gain(v.cash)} / {key==='hold'?'—':gain(v.edge)}</p>
 <p className="gold">{v.failed.length?tr('ยังไม่ผ่าน','Unmet')+' · '+v.failed.map(k=>labels[k]).join(' · '):tr('ผ่านช่วงนี้','Passed this period')}</p>
 <details><summary>{tr('กฎและข้อจำกัด','Method and limitations')}</summary>
 <p>{tr('ใช้จุดเข้าเดียวกับ Phase 72 ลงครั้งละ 25% ของพอร์ตและรอครบ 7 วันก่อนเข้าเหรียญเดิมอีกครั้ง หักค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อขา','Phase 72 entries, 25% of equity each. Wait seven days before re-entry even if sold early. Fees 0.10% and slippage 0.05% each side.')}</p>
 <p>{tr('ATR ใช้ 14 ชั่วโมงก่อนหน้า เลื่อนจุดหยุดต่ำกว่ายอด 5% ตั้งแต่แท่งถัดไป แบบเริ่มเมื่อบวก 5% มี SL 5% ตั้งแต่เข้า หากแตะทั้งสองทางคิดจุดหยุดก่อน ราคากระโดดข้ามใช้ราคาเปิด','ATR uses the prior 14 hours. Trails move 5% below peaks from the next minute. Delayed trail starts with a 5% stop. Stop first for ambiguous bars. Gaps fill at open.')}</p>
 <p>{tr('สุ่มช่วง 14 วัน 20,000 ครั้งจากผลตอบแทนรายวัน ปรับสำหรับ 28 การเปรียบเทียบ ช่วงหลักเคยใช้วิจัยแล้ว ผลย้อนหลังไม่รับประกันกำไร','20,000 paired 14-day resamples of daily growth adjusted for 28 comparisons. Primary periods were studied before. Historical results do not guarantee profits.')}</p>
 </details></section>
 <section className="panel panel-pad mt-4"><h2>{tr('ประวัติจำลอง','Simulated trades')} · {labels[key]}</h2>
 <div className="table-scroll max-h-96"><table>{head([tr('เหรียญ','Asset'),tr('เวลาเข้า','Entry time'),tr('ออก','Exit time'),tr('เหตุผล','Reason'),tr('ราคาเข้า','Entry'),tr('ราคาขาย','Exit'),tr('ลงทุน','Allocation'),tr('ต้นทุน','Costs'),tr('กำไรสุทธิ','Net P&L')])}
 <tbody>{[...v.history].reverse().map(t=><tr key={t.t+t.symbol}><td>{t.symbol}</td><td>{time(t.t)}</td><td>{time(t.exit)}</td><td>{labels[t.why]}</td><td>{f(t.entry,2)}</td><td>{f(t.sale,2)}</td><td>{f(t.budget,2)}</td><td>{f(t.cost,2)}</td><td>{f(t.pnl,2)}</td></tr>)}</tbody></table></div></section>
 </main>
}
