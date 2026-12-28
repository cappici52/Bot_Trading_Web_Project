import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Score={n:number;wins:number;net:number;gross:number;stress:number;legs:number;halves:number[][];baseBound?:number;cashBound?:number}
type Panel={total:number;excluded:number;scores:Record<string,Score>}
type Report={choice:string;passed:boolean;periods:Record<string,{groups:Record<string,Panel>}>}

export default function Phase88(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>()
 const [group,choose]=useState('all'),[period,select]=useState('extra'),[rule,pick]=useState('')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study88.json',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!data)return <main className="workspace">{data===null?tr('ยังไม่มีรายงาน รัน python -m server.phase88','Report unavailable. Run python -m server.phase88'):'…'}</main>
 const names:Record<string,string>={base:tr('วิธีเดิม','Original'),fixed:tr('ขายที่ TP2','Fixed TP2'),resistance:tr('แนวต้าน','Resistance'),split:tr('แบ่งขาย','Scale out'),even:tr('เลื่อนไปคุ้มทุน','Breakeven'),atr:tr('เลื่อนตาม ATR','ATR trail'),trend:tr('แนวโน้มกลับตัว','Trend reversal')}
 const desc:Record<string,string>={
  base:tr('เริ่มเลื่อนจุดหยุดหลัง TP1 ตามระยะเดิม และขายที่ TP3','Trail at the original distance after TP1 and exit at TP3.'),
  fixed:tr('ขายทั้งหมดที่ TP2 คงจุดหยุดเดิม','Sell all at TP2 with the original stop.'),
  resistance:tr('ขายที่แนวต้านตอนสร้างแผน หากไม่สูงกว่าราคาเข้าใช้ TP2','Sell at frozen resistance or TP2 if resistance is at or below entry.'),
  split:tr('ขายทีละหนึ่งในสามที่ TP1, TP2 และ TP3 ส่วนที่เหลือใช้จุดหยุดเดิม','Sell a third at each target. Remaining units retain the initial stop.'),
  even:tr('หลัง TP1 เลื่อนจุดหยุดให้คุ้มต้นทุนปกติในนาทีถัดไป ขายที่ TP3 ราคากระโดดอาจทำให้ขาดทุน','After TP1 move the stop to cover normal costs next minute. Exit at TP3. Gaps can still cause losses.'),
  atr:tr('หลัง TP1 เลื่อนจุดหยุดตามราคาสูงสุดลบสองเท่าของ ATR 14 แท่งปิด 15 นาที','After TP1 trail the peak by twice the 14-bar ATR of closed 15m candles.'),
  trend:tr('ขายที่ราคาเปิดหลังแท่ง 15 นาทีปิดเมื่อ SMA 5 ไม่สูงกว่า SMA 14','Exit at the open after a 15m close with SMA 5 at or below SMA 14.')}
 const groups={all:tr('ทั้งหมด','All'),BTCUSDT:'BTC',ETHUSDT:'ETH',SOLUSDT:'SOL',day:tr('ภายในวัน','Day'),swing:'Swing',position:tr('ถือยาว','Position')}
 const periods:Record<string,string>={extra:tr('ช่วงเพิ่ม · ส.ค. 24 – มี.ค. 25','Extra · Aug 24 – Mar 25'),'2024':tr('เม.ย.–ก.ค. 2024','Apr–Jul 2024'),'2025':tr('เม.ย.–ก.ค. 2025','Apr–Jul 2025')}
 const tabs=(labels:Record<string,string>,active:string,setKey:(s:string)=>void)=><div className="meta-nav my-3 flex-wrap">{Object.entries(labels).map(([k,v])=><button key={k} aria-pressed={active===k} onClick={()=>setKey(k)}>{v}</button>)}</div>
 const money=(v:number)=><b className={v<0?'h-down':v>0?'h-up':''}>{v>0?'+':''}{f(v,2)}</b>
 const k=rule||data.choice,p=data.periods[period].groups[group],s=p.scores[k]
 const test=data.periods.extra.groups.all.scores[data.choice]
 const rate=(v:Score)=>v.n?f(v.wins/v.n*100,2)+'%':'—'
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">88 · {tr('จำลองย้อนหลัง','Historical replay')}</span>
 <a className="h-up" href={routes[89]}>{tr('คัดแผนตามตลาด','Market filters')} ↗</a>
 <a className="h-up" href={routes[87]}>Phase 87 ↗</a><a className="h-up" href={routes[35]}>{tr('แผนเทรด','Planner')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('จุดเข้าเดียวกัน ขายต่างกัน','Same entries, different exits')}</h1>
 <p>{tr('ใช้จุดเข้าที่ผ่านตัวกรองความคุ้มค่า Phase 87 · หน่วย USDT','Phase 87 cost-filtered entries · USDT')}</p></div></div>
 <section className="panel panel-pad">
 <h2 className="gold">{tr('ผลหลักทุกเหรียญในช่วงเพิ่ม','Primary result across assets in extra period')} · {names[data.choice]} · {data.passed?tr('ผ่านเกณฑ์วิจัย','Research checks passed'):tr('ยังไม่ผ่าน','Not validated')}</h2>
 <p>{tr('เลือกวิธีที่ผลสุทธิเมื่อต้นทุนสูงในช่วงที่แย่กว่าของสองช่วงเดิมสูงที่สุด แล้วล็อกก่อนทดสอบช่วงเพิ่ม','Locked the alternative with the strongest worst-window stressed net across the original two periods.')}</p>
 <div className="grid gap-4 sm:grid-cols-3 my-4">
 <div>{tr('ปิดครบ / ขั้นต่ำ','Closes / minimum')}<div className="text-2xl">{test.n} / 100</div></div>
 <div>{tr('กำไรสุทธิ','Net profit')}<div className="text-2xl">{money(test.net)}</div></div>
 <div>{tr('สุทธิเมื่อต้นทุนเพิ่ม 50%','Net at 1.5× costs')}<div className="text-2xl">{money(test.stress)}</div></div>
 </div>
 <p>{tr('ขอบล่างเมื่อต้นทุนสูง เทียบเงินสด / วิธีเดิม','Stressed lower bounds vs cash / original')} {money(test.cashBound!)} / {money(test.baseBound!)}</p>
 <p className="hint">{tr('ต้องกำไรทั้งสองครึ่งช่วงที่ต้นทุนปกติและสูง ขอบล่างทั้งคู่ต้องเป็นบวก สุ่มจับคู่ตามวันเข้าเป็นช่วง 30 วัน 20,000 ครั้ง','Require positive net and stressed results in both halves and both bounds above zero. 20,000 paired 30-day draws by entry date.')}</p>
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('เปรียบเทียบ 7 วิธีขาย','Compare seven exits')}</h2>
 {tabs(periods,period,select)}{tabs(groups,group,choose)}
 <p>{tr('จำนวนที่เข้า','Entries')} {p.total} · {tr('ตัดออกทุกวิธีเพราะยังไม่ครบ','Excluded across rules as unfinished')} {p.excluded}</p>
 <div className="table-scroll"><table><thead><tr>{[tr('เลือกวิธี','Select rule'),tr('ชนะ / ปิด','Wins / closed'),tr('อัตราชนะ','Win rate'),tr('ก่อนต้นทุน','Gross'),tr('ต้นทุน','Costs'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','Stress net'),tr('ต่างจากเดิม','vs original')].map(x=><th key={x}>{x}</th>)}</tr></thead>
 <tbody>{Object.entries(p.scores).map(([id,v])=><tr key={id} className={id===k?'h-selected':''}><td><button aria-pressed={id===k} onClick={()=>pick(id)}>{names[id]}</button></td><td>{v.wins} / {v.n}</td><td>{rate(v)}</td><td>{money(v.gross)}</td><td>{f(v.gross-v.net,2)}</td><td>{money(v.net)}</td><td>{money(v.stress)}</td><td>{money(v.net-p.scores.base.net)}</td></tr>)}</tbody></table></div>
 <h2 className="mt-4">{names[k]} · {s.legs} {tr('ครั้งขาย','sale fills')}</h2>
 <p>{desc[k]}</p>
 {s.halves.map(([net,stress],i)=><p key={i}>{i?tr('ครึ่งหลัง','Second half'):tr('ครึ่งแรก','First half')} · {tr('สุทธิ / ต้นทุนสูง','Net / stress')} {money(net)} / {money(stress)}</p>)}
 <p className="hint">{tr('ยึดเวลาเข้าเพื่อแบ่งครึ่ง ทุกวิธีมีจุดหยุดเริ่มต้นและเวลาสิ้นสุดเดียวกัน อัตราชนะคิดจากกำไรสุทธิเป็นบวก แผนอาจซ้อนกัน ไม่ใช้พอร์ตร่วม ข้อมูลราคาเสนอซื้อขายและข่าวไม่ครบ ไม่มีการเปลี่ยนแผนสด','Halves use entry times. All rules share an initial stop and time limit. Wins require positive net. Plans can overlap without shared capital. Quote and news history incomplete. No live changes.')}</p>
 </section></main>
}
