import {useEffect,useState} from 'react'
import type {Report} from './Planner35'
import {useLocale} from './locale'
import Evidence68 from './Evidence68'
import {routes} from './navigation36'

type Round={weights:Record<string,number>;at:number;assets:string[];value:number;fee:number}
type Account={net:number;stress:number;drawdown:number;fees:number;history:Round[]}
type Panel={start:number;end:number;rows:Record<string,Account>;edges:Record<string,number>;failed:string[]}
type Study={dev:Panel;test:Panel;passed:boolean}
type Props={data?:Report;labels:Record<string,string>;guidance:Record<string,string>;error:boolean}

export default function Phase67({data,labels,guidance,error}:Props){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const adaptive=location.search==='?phase68'
 const strategy=adaptive?'adaptive':'rotation'
 const [study,set]=useState<Study|null>()
 const [key,choose]=useState<'dev'|'test'>('test')
 const [symbol,select]=useState('BTCUSDT')
 useEffect(()=>{
  const c=new AbortController()
  fetch(adaptive?'/rotation68.json':'/rotation67.json',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[adaptive])
 const scan=data?.scans[symbol], plan=scan?.plan
 const band=plan?Math.floor(plan.score/10)*10:0
 const stat=data?.stats.find(x=>x.style===plan?.style&&x.band===band)
 const panel=study?.[key]
 const names:Record<string,string>={adaptive:tr('ปรับตามความผันผวน','Volatility mix'),rotation:tr('เลือกหนึ่งเหรียญ','Pick one'),matched:tr('แบ่งครึ่งวันเดียวกัน','Matched split'),constant:tr('แบ่งครึ่งทุกรอบ','Always split'),btc:tr('ถือ BTC เต็มพอร์ต','100% BTC'),cash:'USDT'}
 const reasons:Record<string,string>={halves:tr('บวกทั้งสองครึ่ง','Positive in both halves'),stress:tr('บวกเมื่อต้นทุนสูง','Positive under stress'),drawdown:tr('ขาดทุนจากยอดสูงสุด ≤30%','Drawdown ≤30%'),returns:adaptive?tr('ชนะวิธีเลือกเหรียญ ทั้งสองพอร์ตแบ่งครึ่ง และเงินสดทั้งสองต้นทุน','Beat single pick, both splits and cash at both costs'):tr('ชนะทั้งสองพอร์ตแบ่งครึ่งและเงินสดที่ต้นทุนทั้งสองระดับ','Beat both splits and cash at both costs'),evidence:adaptive?tr('ขอบล่างเทียบทั้งสี่พอร์ตเป็นบวก','Positive lower bounds vs all four controls'):tr('ขอบล่างเทียบทั้งสามพอร์ตเป็นบวก','Positive lower bounds vs all three controls')}
 const date=(ms:number)=>new Date(ms).toISOString().slice(0,10)
 const pct=(v:number)=><span className={v<0?'h-down':v>0?'h-up':''}>{f(100*v,2)}%</span>
 const heads=(items:string[])=><thead><tr>{items.map(x=><th key={x}>{x}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">{adaptive?68:67} · {tr('จำลองเท่านั้น','Paper only')}</span>
 <a className="h-up" href={routes[69]}>{tr('ตรวจแผนที่ไม่ได้เข้า','Skipped plan audit')} ↗</a>
 <a className="h-up" href={routes[35]}>{tr('กราฟและคิวติดตาม','Charts and queue')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('ผู้ช่วยตัดสินใจ','Decision desk')}</h1>
 <p>{tr('สแกนสดจาก Phase 35 · ไม่มีการส่งคำสั่ง · คะแนนเป็นเงื่อนไขที่ผ่าน ไม่ใช่โอกาสชนะ','Phase 35 live scan · No orders · Scores measure rule agreement, not win probability')}</p></div></div>
 <div className="meta-nav mb-3">{['BTCUSDT','ETHUSDT','SOLUSDT'].map(k=>
 <button key={k} aria-pressed={symbol===k} onClick={()=>select(k)}>{k.slice(0,3)} / USDT · {data?.paused?tr('พัก','Paused'):labels[data?.scans[k]?.plan.action??'']??'—'}</button>)}</div>
 {!scan||!plan||data?.paused?<section className="panel panel-pad">{data?.paused?tr('พักการติดตาม','Tracking paused'):!data&&!error?'…':tr('ไม่มีราคาสดที่พร้อมใช้ · งดแสดงแผน','No eligible live quote · Plan unavailable')}</section>:
 <div className="hz-grid">
 <section className="panel panel-pad">
 <h2>{symbol.slice(0,3)} / USDT · <span className="gold">{labels[plan.action]}</span></h2>
 <p>{labels[plan.state]} · {labels[plan.style]} · {plan.scale} · {plan.score}/100</p>
 <p className="hint">Bid {f(scan.bid,2)} · Ask {f(scan.ask,2)} · {time(scan.at)}</p>
 <h3 className="mt-4">{tr('เงื่อนไขที่ต้องรอ','What to wait for')}</h3>
 {plan.blocks.length?plan.blocks.map(k=><p key={k}>• {guidance[k]??k}</p>):<p>{tr('รอยืนยันราคาและแรงซื้อจากรอบถัดไป','Wait for subsequent confirmation of price and buying pressure.')}</p>}
 <p className="hint mt-3">{tr('ผ่านแล้ว','Met')} · {Object.keys(plan.flags).filter(k=>plan.flags[k]).map(k=>labels[k]).join(' · ')||'—'}</p>
 <p>{tr('ข่าว','News')} · {labels[data?.news??'']??'—'}</p></section>
 <section className="panel panel-pad">
 <h2>{tr('แผนสมมติหากยืนยันได้','Hypothetical plan if confirmed')}</h2>
 <p className="hint">{tr('ทุนจำลอง 10,000 USDT · ยังไม่มีการเข้าเทรดจากหน้านี้','10,000 USDT model balance · No entry from this page')}</p>
 <dl className="grid grid-cols-2 gap-3 mt-4">{[
 [tr('ราคาเข้า','Entry'),f(plan.entry,2)],[tr('หยุดขาดทุน','Stop'),f(plan.stop,2)],
 [tr('เงินลงทุน','Allocation'),f(plan.investment,2)+' USDT'],[tr('จำนวน','Quantity'),f(plan.units,8)+' '+symbol.slice(0,3)],
 ['TP1',f(plan.targets[0],2)],['TP2',f(plan.targets[1],2)],['TP3',f(plan.targets[2],2)],[tr('เสี่ยงโดยประมาณ','Est. risk'),f(plan.risk,2)+' USDT']
 ].map(([k,v])=><div key={k}><dt className="hint">{k}</dt><dd className="font-mono">{v}</dd></div>)}</dl>
 <p className="hint mt-4">{tr('หมดอายุ','Expires')} · {time(plan.expires)}</p></section>
 <section className="panel panel-pad">
 <h2>{tr('หลักฐานจากการติดตามสด','Forward evidence')}</h2>
 <p>{labels[plan.style]} · {band}–{Math.min(band+9,100)} · {tr('รวมทุกเหรียญ','All assets pooled')}</p>
 <p className="gold mt-4">{!stat||stat.completed<30?tr('ข้อมูลยังน้อยกว่า 30 แผนที่ปิดแล้ว','Fewer than 30 completed plans'):tr('สถิติเชิงพรรณนาเท่านั้น','Descriptive results only')}</p>
 <p>{tr('ปิดแล้ว','Closed')} {stat?.completed??0} · {tr('ขาดช่วง','Interrupted')} {stat?.gaps??0}</p>
 {stat&&stat.completed>0&&<><p>{tr('กำไร','Profitable')} {stat.wins} · {tr('ไม่กำไร','Nonpositive')} {stat.completed-stat.wins} · {f(100*stat.wins/stat.completed,1)}%</p>
 <p>{tr('กำไรสุทธิรวม','Total net P&L')} {stat.pnl==null?'—':f(stat.pnl,2)} USDT</p></>}
 <p className="hint mt-3">{tr('นับเฉพาะแผนที่ปิดแล้วในรูปแบบและช่วงคะแนนเดียวกัน ผลนี้ยังยืนยันความแม่นของแผนรายเหรียญไม่ได้','Only closed plans with this style and score band count toward results. These cannot establish accuracy for an individual asset.')}</p></section></div>}
 {adaptive&&<Evidence68 data={data} symbol={symbol} labels={labels}/>}
 <section className="panel panel-pad mt-4">
 <h2>{adaptive?tr('วิจัยย้อนหลัง · ปรับสัดส่วน BTC และ ETH','Historical study · Adaptive BTC and ETH weights'):tr('วิจัยย้อนหลัง · เลือก BTC, ETH หรือเงินสด','Historical study · BTC, ETH or cash')}</h2>
 <p>{tr('กลยุทธ์แยกจากแผนสดด้านบน · ใช้ช่วงข้อมูลเดิมของ Phase 65','Separate from live plans above · Reuses Phase 65 dates')}</p>
 {study&&panel?<><div className="meta-nav my-4">{(['dev','test'] as const).map(k=><button key={k} aria-pressed={key===k} onClick={()=>choose(k)}>{date(study[k].start)} – {date(study[k].end)}</button>)}</div>
 <p className="gold">{study.passed?tr('ผ่านทั้งสองช่วง','Passed both periods'):tr('ยังไม่ผ่านครบทั้งสองช่วง','Did not pass both periods')} · {tr('ส่วนต่างจากแบ่งครึ่งวันเดียวกัน','Gap vs matched split')} {f((panel.rows[strategy].net-panel.rows.matched.net)*100,2)} {tr('จุดเปอร์เซ็นต์','pp')}</p>
 <div className="table-scroll"><table>{heads([tr('กลยุทธ์','Strategy'),tr('ผลสุทธิ','Net'),tr('ต้นทุน ×1.5','1.5× costs'),tr('ขาดทุนสูงสุด','Max drawdown'),tr('ต้นทุน USDT','Costs USDT'),tr('ขอบล่างเทียบพอร์ตนี้','Lower bound vs row')])}
 <tbody>{Object.entries(panel.rows).map(([k,r])=><tr key={k}><td>{names[k]}</td><td>{pct(r.net)}</td><td>{pct(r.stress)}</td><td>{f(r.drawdown*100,2)}%</td><td>{f(r.fees,2)}</td><td>{panel.edges[k]==null?'—':pct(panel.edges[k])}</td></tr>)}</tbody></table></div>
 <p>{tr('เกณฑ์ที่ไม่ผ่านในช่วงนี้','Unmet in this period')} · {panel.failed.map(k=>reasons[k]).join(' · ')||'—'}</p>
 <p className="hint">{adaptive?tr('ทุก 14 วัน ถ้า BTC เหนือ SMA50 และมีเหรียญบวกใน 30 วัน ให้แบ่งทุน 25% ระหว่าง BTC กับ ETH ตามส่วนกลับของความผันผวนรายวัน 30 วัน จำกัดแต่ละเหรียญไว้ที่ 25–75% ของส่วนลงทุน หากไม่ผ่านถือเงินสด คิดต้นทุนขาละ 0.15%','Every 14 days if BTC exceeds SMA50 and at least one 30-day return is positive, split 25% of capital by inverse 30-day daily volatility. Each gets 25–75% of that allocation. Otherwise hold cash. Cost 0.15% per side.'):tr('ทุก 14 วัน หาก BTC เหนือ SMA50 ให้เลือกเหรียญที่บวกมากสุดใน 30 วัน ใช้เงิน 25% หรือถือเงินสดหากไม่ผ่าน พอร์ตเทียบแบ่ง 12.5% ต่อเหรียญ ต้นทุนขาละ 0.15% ขอบล่างมาจากการสุ่มช่วง 30 วันเมื่อต้นทุนสูง','Every 14 days when BTC exceeds SMA50, put 25% in the strongest positive 30-day performer. Otherwise hold cash. Splits target 12.5% each. Cost per side 0.15%. Lower bounds use stressed 30-day block resampling.')}</p>
 <details><summary>{tr('ดูการจัดพอร์ตย้อนหลัง','Historical allocations')}</summary>
 <div className="table-scroll max-h-96"><table>{heads(['UTC',adaptive?'BTC / ETH / USDT':tr('เลือก','Pick'),tr('มูลค่า USDT','Equity USDT'),tr('แบ่งครึ่งวันเดียวกัน','Matched split')])}
 <tbody>{panel.rows[strategy].history.map((h,i)=><tr key={h.at}><td>{date(h.at)}</td><td>{adaptive?[h.weights.BTCUSDT??0,h.weights.ETHUSDT??0,h.assets.length ? .75:1].map(w=>f(100*w,2)+'%').join(' / '):h.assets[0]?.slice(0,3)??'USDT'}</td><td>{f(h.value,2)}</td><td>{f(panel.rows.matched.history[i].value,2)}</td></tr>).reverse()}</tbody></table></div></details></>:study===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}
 </section></main>
}
