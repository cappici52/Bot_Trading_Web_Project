import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Performance={net:number;stress:number;dd:number}
type Method=Performance & {failures:string[];bounds:Record<string,number|null>;regimes:Record<string,{n:number;mean:number|null;own:number|null;btc:number|null}>}
type Panel={symbol:string;extra:boolean;n:number;total:number;own:Performance;btc:Performance;methods:Record<string,Method>}
type Report={eligible:string[];tail:number;panels:Panel[]}

export default function Phase51(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [asset,select]=useState('BTCUSDT')
 const [method,choose]=useState('trend14')
 const [relative,show]=useState(false)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase51',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x?:number|null,n=2)=>x==null?'—':f(x*100,n)+'%'
 const names:Record<string,string>={trend7:tr('7 วัน','7 days'),trend14:tr('14 วัน','14 days'),trailing:'Trailing 8%',mix:tr('ผสม 70/30','Mix 70/30'),dynamic:tr('ปรับอัตโนมัติ','Dynamic')}
 const reasons:Record<string,string>={coverage:tr('ข้อมูลต่ำกว่า 90%','Coverage below 90%'),net:tr('สุทธิไม่ชนะเกณฑ์','Net hurdle missed'),stress:tr('ต้นทุนสูงไม่ชนะเกณฑ์','Stress hurdle missed'),dd:tr('ลดลงจากยอดสูงสุดเกินเกณฑ์','Drawdown limit exceeded'),own:tr('หลักฐานเทียบเหรียญยังไม่พอ','Uncertain vs coin'),btc:tr('หลักฐานเทียบ BTC ยังไม่พอ','Uncertain vs BTC')}
 const states:Record<string,string>={bull:tr('ขาขึ้น','Bull'),flat:tr('แกว่งตัว','Sideways'),bear:tr('ขาลง','Bear')}
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const panel=report?.panels.find(p=>p.symbol===asset)
 const m=panel?.methods[method]
 const coin=(s:string)=>s.replace('USDT','')
 const button=(active:boolean)=>active?'!text-emerald-300 !border-emerald-400 !bg-emerald-950':''
 const wins=report?.panels.reduce((n,p)=>n+Object.values(p.methods).filter(r=>r.net>p.own.net).length,0)
 const methods=Object.keys(names)
 const own=tr('ถือเหรียญ','Hold coin')
 const btc=tr('ถือ BTC','Hold BTC')
 const detail=(p:Panel,k:string)=>{select(p.symbol);choose(k)}
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">USDT · 51</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('กลยุทธ์ใช้ได้กับเหรียญอื่นไหม','Do strategies transfer across coins?')}</h1>
 <p>{tr('ย้อนหลัง · ทุนจำลอง 10,000 USDT ต่อวิธี · ไม่มีคำสั่งซื้อขาย','Historical replay · 10,000 USDT per strategy · No orders')}</p></div></div>
 {!report||!panel||!m?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <div className="flex flex-wrap gap-x-8 gap-y-2 mb-3"><strong>{tr('ชนะการถือเหรียญหลังหักต้นทุน','Beat own coin after costs')} · {wins} / {report.panels.length*methods.length}</strong>
 <strong className="gold">{tr('ผ่านทุกเหรียญเพื่อพิจารณาทดลองต่อ','Eligible for paper review')} · {report.eligible.length} / {methods.length}</strong></div>
 <div className="flex gap-2 flex-wrap mb-3">{[tr('สุทธิสะสม','Net return'),tr('ส่วนต่างจากถือเหรียญ (จุดเปอร์เซ็นต์)','Difference vs coin (pp)')].map((v,i)=><button key={v} aria-pressed={relative===!!i} className={button(relative===!!i)} onClick={()=>show(!!i)}>{v}</button>)}</div>
 {[false,true].map(extra=><div key={String(extra)} className="mb-4">
 <h2>{extra?tr('ชุดทดสอบเพิ่ม · ก.พ. 2019 – ต.ค. 2020','Additional test · Feb 2019 – Oct 2020'):tr('ข้อมูลที่เคยใช้ · ก.ค. 2022 – ก.ค. 2025','Reused history · Jul 2022 – Jul 2025')}</h2>
 <div className="table-scroll"><table>{head([tr('เหรียญ','Coin'),tr('วันที่ครบ','Matched days'),own,btc,...Object.values(names)])}<tbody>
 {report.panels.filter(p=>p.extra===extra).map(p=><tr key={p.symbol}><td>{coin(p.symbol)}</td><td className={p.n/p.total<.9?'gold':''}>{p.n} / {p.total}</td><td>{pct(p.own.net)}</td><td>{pct(p.btc.net)}</td>
 {methods.map(k=>{const v=p.methods[k].net;return <td key={k}><button aria-label={coin(p.symbol)+' '+names[k]} aria-pressed={panel===p&&method===k} className={button(panel===p&&method===k)} onClick={()=>detail(p,k)}><span className={v>p.own.net?'h-up':v<0?'text-red-400':''}>{relative?f(100*(v-p.own.net),2):pct(v)}</span></button></td>})}</tr>)}
 </tbody></table></div></div>)}
 <p className="hint">{tr('กดค่ากลยุทธ์เพื่อดูรายละเอียด สีเขียวคือชนะถือเหรียญ สองคอลัมน์อ้างอิงแสดงผลสุทธิเสมอ ไม่ควรเทียบข้ามช่วงเวลาโดยตรง','Select a strategy cell for details. Green beats the coin. Benchmark columns always show net returns. Dates differ across panels.')}</p>
 <p className="gold">{tr('ตัดวันที่ข้อมูลไม่ครบและปิดสถานะเมื่อจบช่วงต่อเนื่อง ผลซื้อแล้วถือจึงครอบคลุมเฉพาะวันที่จับคู่ได้','Gaps end positions. Hold returns cover matched segments only.')}</p>
 </section>
 <section className="panel panel-pad"><h2>{coin(asset)} · {names[method]} · {pct(panel.n/panel.total)}</h2>
 <div className="flex flex-wrap gap-2 my-3">{report.panels.map(p=><button key={p.symbol} className={button(p===panel)} onClick={()=>select(p.symbol)}>{coin(p.symbol)}</button>)}</div>
 <div className="flex flex-wrap gap-2 mb-3">{methods.map(k=><button key={k} className={button(k===method)} onClick={()=>choose(k)}>{names[k]}</button>)}</div>
 <p className="gold">{m.failures.length?m.failures.map(k=>reasons[k]).join(' · '):tr('ผ่านเฉพาะเหรียญนี้','Pass on this coin')}</p>
 <div className="table-scroll"><table>{head([tr('วิธี','Method'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','Costs ×1.5'),tr('ลดลงสูงสุด','Max drawdown')])}
 <tbody>{[m,panel.own,panel.btc].map((s,i)=><tr key={i}><td>{[names[method],own,btc][i]}</td><td>{pct(s.net)}</td><td>{pct(s.stress)}</td><td>{pct(s.dd)}</td></tr>)}</tbody></table></div>
 {panel.extra&&<p>{tr('ขอบล่างของผลต่างเฉลี่ยรายวันหลังปรับการทดสอบหลายครั้ง','Adjusted lower bounds for daily mean differences')} · {own} {pct(m.bounds.own,3)} · BTC {pct(m.bounds.btc,3)}</p>}
 <h2 className="mt-4">{tr('ผลเฉลี่ยรายวันตามตลาดของเหรียญ','Daily mean by local market regime')}</h2>
 <div className="table-scroll"><table>{head([tr('ตลาด','Regime'),tr('วัน','Days'),names[method],own,btc])}
 <tbody>{Object.entries(m.regimes).map(([k,g])=><tr key={k}><td>{states[k]}</td><td>{g.n}</td><td>{pct(g.mean,3)}</td><td>{pct(g.own,3)}</td><td>{pct(g.btc,3)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ใช้ผลตอบแทน 28 วันก่อนตัดสินใจ ตั้งแต่ +10% เป็นขาขึ้น ตั้งแต่ −10% ลงไปเป็นขาลง ที่เหลือเป็นตลาดแกว่งตัว','Trailing 28-day returns before the decision. Bull at +10% or higher, bear at −10% or lower, sideways in between.')}</p></section>
 <section className="panel panel-pad"><h2>{tr('เกณฑ์คัดเลือก','Selection rules')}</h2>
 <p>{tr('ทุกเหรียญต้องมีข้อมูลครบอย่างน้อย 90% กำไรสุทธิเป็นบวกและชนะถือเหรียญที่ต้นทุนขาละ 0.15% และ 0.225% ลดลงจากจุดสูงสุดไม่เกิน 30% และไม่แย่กว่าถือเหรียญ','Every coin needs ≥90% coverage and positive returns above passive at both 0.15% and 0.225% per side. Drawdown must stay within 30% and be no worse than passive.')}</p>
 <p>{tr('XRP และ LTC ต้องมีขอบล่างเหนือศูนย์เทียบทั้งถือเหรียญและ BTC สุ่มกลุ่มละ 28 วัน 10,000 ครั้ง ปรับ Bonferroni สำหรับ 20 การเปรียบเทียบ','XRP and LTC also need positive lower bounds vs coin and BTC. 10,000 resamples of 28-day blocks with Bonferroni correction for 20 comparisons.')}</p>
 <p className="hint">{tr('ชุดเพิ่มเติมเป็นข้อมูลเก่า การเทียบ BTC ไม่แยกสาเหตุของกำไรและยังยืนยันผลอนาคตไม่ได้','The additional panel is historical. BTC comparisons cannot establish causality or future performance.')}</p></section>
 </>}
 </main>
}
