import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Round={weights?:Record<string,number>;trend?:boolean;candidates?:string[];at:number;assets:string[];cash:number;fee:number;value:number}
type Account={net:number;stress:number;drawdown:number;fees:number;turnover:number;curve:number[];history:Round[];first:number;second:number}
type Score=Account&{empty:number;failed:string[];cashBound:number;edge:number}
type Panel={start:number;end:number;assets:string[];btc:Account;cash:Account;rows:Record<string,Score>}
type Report={selected:string;passed:string[];capital:number;dev:Panel;test:Panel}

export default function Phase65({risk=false}:{risk?:boolean}){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [r,set]=useState<Report|null>()
 const [key,choose]=useState<'dev'|'test'>('test')
 const [detail,inspect]=useState('')
 useEffect(()=>{
  const c=new AbortController()
  fetch(risk?'/rotation66.json':'/rotation65.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(data=>{if(!c.signal.aborted)set(data)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[risk])
 const [cursor,move]=useState<number|null>(null)
 const date=(t:number)=>new Date(t).toISOString().slice(0,10)
 const pct=(v:number)=><span className={v<0?'text-red-400':v>0?'h-up':''}>{f(v*100,2)}%</span>
 const head=(labels:string[])=><thead><tr>{labels.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const failures:Record<string,string>={reduced:tr('ลดการขาดทุนจากจุดสูงสุดเทียบวิธีเดิม','Lower drawdown than original'),halves:tr('บวกทั้งสองครึ่ง','Positive in both halves'),stress:tr('บวกเมื่อต้นทุนสูง','Positive under stress'),benchmark:tr('ชนะ BTC ทั้งสองต้นทุน','Beat BTC under both costs'),drawdown:tr('ขาดทุนสูงสุดไม่เกิน 30%','Drawdown ≤30%'),cash:tr('ขอบล่างเทียบเงินสดเป็นบวก','Positive lower bound vs cash'),edge:tr('ขอบล่างเทียบ BTC เป็นบวก','Positive lower bound vs BTC')}
 if(!r)return <main className="workspace mx-auto">{r===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</main>
 const p=r[key],id=detail||r.selected,s=p.rows[id]
 const names:Record<string,string>={original:tr('เดิม 30/14','Original 30/14'),trend:tr('แนวโน้ม BTC','BTC trend'),vol:tr('ความผันผวน','Volatility'),cap:tr('เพดานรายเหรียญ','Asset cap'),combined:tr('ใช้ทั้งสามกฎ','All controls')}
 const label=(k:string)=>risk?names[k]??k:k
 const exposure=(a:Account)=>a.history.reduce((v,h)=>v+1-h.cash/h.value,0)/a.history.length
 const last=s.curve.length-1
 const i=Math.min(cursor??last,last)
 const top=Math.max(...s.curve,...p.btc.curve,r.capital)*1.04
 const y=(v:number)=>200-195*v/top
 const points=(a:Account)=>a.curve.map((v,j)=>[j*900/last,y(v)].join(',')).join(' ')
 const accounts:Record<string,Account>={BTC:p.btc,USDT:p.cash,...p.rows}
 const assets=(list:string[])=>list.map(x=>x.replace(/USDT$/,'')).join(' · ')
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">{risk?'RISK · 66':'MOMENTUM · 65'}</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{risk?tr('ลดความเสี่ยงพอร์ตตามแรงส่ง','Momentum portfolio risk controls'):tr('พอร์ตตามแรงส่งเทียบกับ BTC','Momentum portfolios vs BTC')}</h1>
 <p>{tr('จำลองย้อนหลัง · ทุนต่อพอร์ต','Historical replay · Starting balance')} {f(r.capital,0)} USDT · {tr('ไม่มีคำสั่งซื้อขาย','No orders')}</p></div></div>
 <section className="panel panel-pad">
 <h2>{tr('ผ่านทั้งสองชุด','Passed both panels')} · {r.passed.length}/{risk?4:9} {r.passed.map(label).join(', ')}</h2>
 <p>{risk?tr('วัดแรงส่ง 30 วัน ปรับทุก 14 วัน · เปรียบเทียบกับวิธีเดิมของ Phase 65 บนข้อมูลที่เคยใช้แล้ว','30-day momentum, 14-day rebalance · Same histories as Phase 65, compared with the original rule'):tr('วิธีที่เลือกจากชุดแรกเมื่อต้นทุนเพิ่ม 50%','Development pick at 1.5× costs')} {!risk&&<>· {r.selected} · {tr('วัดแรงส่ง / ปรับพอร์ต (วัน)','Lookback / rebalance (days)')}</>}</p>
 <div className="meta-nav my-4">{(['dev','test'] as const).map(k=><button key={k} aria-pressed={k===key} onClick={()=>{choose(k);move(null)}}>
 {k==='dev'?tr('คัดเลือก · 39 เหรียญ','Develop · 39 assets'):tr('ตรวจซ้ำ · 24 เหรียญ','Validate · 24 assets')}</button>)}</div>
 <div className="meta-nav mb-3">{Object.keys(p.rows).map(k=><button key={k} aria-pressed={id===k} onClick={()=>inspect(k)}>{label(k)}{!risk&&k===r.selected?' ★':''}</button>)}</div>
 <div className="flex gap-4 flex-wrap"><strong>{date(p.start+i*86400000)} UTC</strong>
 <span className="h-up">{label(id)} · {f(s.curve[i],2)}</span><span className="gold">BTC · {f(p.btc.curve[i],2)}</span><span>USDT · {f(r.capital,0)}</span></div>
 {risk&&<p>{tr('สัดส่วนลงทุนเฉลี่ย ณ วันปรับพอร์ต','Mean allocation at rebalance')} {f(exposure(s)*100,2)}% · {tr('ขาดทุนจากจุดสูงสุด','Max drawdown')} {f(s.drawdown*100,2)}% · {tr('วิธีเดิม','Original')} {f(p.rows.original.drawdown*100,2)}%</p>}
 <svg viewBox="0 0 900 210" preserveAspectRatio="none" className="w-full h-52"
 role="img" aria-label={tr('มูลค่าพอร์ตแต่ละวันเทียบ BTC และเงินสด','Daily equity against BTC and cash')}
 onPointerMove={e=>{const b=e.currentTarget.getBoundingClientRect();move(Math.max(0,Math.round((e.clientX-b.left)/b.width*last)))}} onPointerLeave={()=>move(null)}>
 {[.25,.5,.75,1].map(x=><line key={x} x1="0" x2="900" y1={y(top*x)} y2={y(top*x)} stroke="#263945"/>)}
 <line x1="0" x2="900" y1={y(r.capital)} y2={y(r.capital)} stroke="#94a3b8" strokeDasharray="5 5"/>
 <polyline points={points(p.btc)} fill="none" stroke="#fbbf24" strokeWidth="2"/>
 <polyline points={points(s)} fill="none" stroke="#52e3bf" strokeWidth="2"/>
 <line x1={i*900/last} x2={i*900/last} y1="0" y2="200" stroke="#94a3b8"/></svg>
 <div className="flex justify-between"><span>{date(p.start)}</span><span>{date(p.end)}</span></div>
 <p className="hint">{risk?tr('แต่ละรอบเลือกสูงสุด 3 เหรียญ กฎแนวโน้มถือเงินสดทั้งหมดเมื่อ BTC ปิดไม่สูงกว่า SMA50 กฎเพดานจำกัดเหรียญละ 15% กฎความผันผวนลดน้ำหนักด้วย 2% หารด้วยความผันผวนรายวันย้อนหลัง 30 วันเมื่อเกิน 2% แบบรวมใช้เพดานก่อนลดน้ำหนัก','Up to three assets. Trend switches to cash when BTC closes at or below SMA50. Cap limits each to 15%. Volatility scales by 2% divided by 30-day daily volatility when above 2%. Combined applies cap before scaling.'):tr('เลือกไม่เกิน 3 เหรียญที่ผลตอบแทนเป็นบวกและชนะ BTC ช่องละหนึ่งในสาม ส่วนที่เหลือถือเงินสด','Up to three positive performers beating BTC. One third per slot, unused slots in cash.')}</p>
 <details><summary>{tr('เหรียญในชุดนี้','Asset universe')}</summary>{assets(p.assets)}</details></section>
 <section className="panel panel-pad mt-4"><h2>{tr('ผลสุทธิสะสม','Cumulative results')}</h2>
 <div className="table-scroll"><table>{head([tr('วิธี','Rule'),tr('มูลค่าปิด','Final USDT'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','1.5× costs'),tr('ขาดทุนสูงสุด','Max DD'),tr('ต้นทุน USDT','Costs USDT'),tr('รอบเงินสดล้วน / รวม','Cash rounds / total')])}
 <tbody>{Object.entries(accounts).map(([k,x])=><tr key={k}><td>{!risk&&k===r.selected?'★ ':''}{label(k)}</td><td>{f(x.curve[last],2)}</td><td>{pct(x.net)}</td><td>{pct(x.stress)}</td><td>{f(x.drawdown*100,2)}%</td><td>{f(x.fees,2)}</td><td>{p.rows[k]?p.rows[k].empty+' / '+x.history.length:'—'}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('หัก 0.15% หรือ 0.225% ของมูลค่าซื้อขายจริง รวมขายออกวันสุดท้าย วัดขาดทุนจากยอดสูงสุดรายวัน','Charge 0.15% or 0.225% on actual turnover including final liquidation. Daily peak-to-trough drawdown.')}</p></section>
 <section className="panel panel-pad mt-4"><h2>{tr('ความสม่ำเสมอ','Consistency')} · {label(id)}</h2>
 <p>{tr('ครึ่งแรก','First half')} {pct(s.first)} · {tr('ครึ่งหลัง','Second half')} {pct(s.second)}</p>
 <p>{tr('ขอบล่างเมื่อต้นทุนสูงเทียบเงินสด','Stressed lower bound vs cash')} {pct(s.cashBound)} · {tr('เทียบ BTC','vs BTC')} {pct(s.edge)}</p>
 <p className="gold">{s.failed.length?tr('เกณฑ์ที่ยังไม่ผ่าน','Unmet criteria')+' · '+s.failed.map(k=>failures[k]).join(' · '):tr('ผ่านชุดนี้','Panel passed')}</p>
 <p className="hint">{tr('สุ่มซ้ำเป็นช่วง 30 วัน 10,000 รอบ ปรับสำหรับ 36 การเปรียบเทียบ เปลี่ยนทั้งเหรียญและช่วงเวลา ผลย้อนหลังไม่รับประกันกำไร','10,000 resamples of 30-day blocks adjusted for 36 comparisons. Assets and dates both change. Historical returns do not guarantee profits.')}</p></section>
 <section className="panel panel-pad mt-4"><h2>{tr('ประวัติปรับพอร์ต','Rebalance history')} · {label(id)}</h2>
 <div className="table-scroll max-h-96"><table>{head(['UTC',tr('เหรียญที่ถือ','Holdings'),tr('เงินสด','Cash'),tr('ต้นทุนรอบนี้','Round costs'),tr('มูลค่าหลังปรับ','After rebalance')])}
 <tbody>{[...s.history].reverse().map(h=><tr key={h.at}><td>{date(h.at)}</td><td>{risk&&h.weights?(Object.entries(h.weights).map(([k,w])=>assets([k])+' '+f(w*100,2)+'%').join(' · ')||(h.candidates?.length&&!h.trend?tr('USDT · ไม่ผ่านแนวโน้ม','USDT · trend blocked'):tr('USDT · ไม่มีเหรียญผ่าน','USDT · no candidates'))):assets(h.assets)||'USDT'}</td><td>{f(h.cash,2)}</td><td>{f(h.fee,2)}</td><td>{f(h.value,2)}</td></tr>)}</tbody></table></div></section>
 </main>
}
