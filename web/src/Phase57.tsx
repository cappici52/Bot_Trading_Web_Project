import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Score={n:number;active:number;perTrade:number|null;wins:number;net:number;stress:number;dd:number;first:number;second:number;lower:number;edge:number;failed:string[]}
type Row={weeks:number;coverage:number;base:number;baseStress:number;scores:Record<string,Score>}
type Panel={assets:string[];rows:Record<string,Row>}
type Report={panels:Record<string,Panel>;passed:string[][]}

export default function Phase57(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [key,choose]=useState('check')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase57',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x:number|null,n=2)=>x==null?'—':f(x*100,n)+'%'
 const value=(x:number|null)=><span className={x==null?'':x<0?'text-red-400':'h-up'}>{pct(x,3)}</span>
 const panel=report?.panels[key]
 const titles:Record<string,string>={early:'2020–03/2021 · 12',screen:'2022–2023 · 24',check:'2024–07/2025 · 24'}
 const states:Record<string,string>={any:tr('ทุกสภาวะ','All'),up:tr('ขาขึ้น','Up'),flat:tr('แกว่งตัว','Sideways'),down:tr('ขาลง','Down')}
 const names:Record<string,string>={revert:tr('กลับสู่ค่าเฉลี่ย','Mean reversion'),breakout:tr('ทะลุแนวต้าน','Breakout')}
 const rows=Object.entries(panel?.rows??{}).flatMap(([id,row])=>Object.entries(row.scores).map(([rule,r])=>({id,row,rule,r})))
 const gates:Record<string,string>={
  data:tr('ข้อมูล ≥90%','Coverage ≥90%'),count:tr('≥50 เทรด','≥50 entries'),
  halves:tr('บวกทั้งสองครึ่ง','Both halves positive'),stress:tr('บวกเมื่อต้นทุนสูง','Positive under stress'),
  benchmark:tr('ชนะซื้อทุกสัปดาห์ทั้งสองต้นทุน','Beat unfiltered at both costs'),
  drawdown:'DD ≤30%',cashCI:tr('ขอบล่างเทียบเงินสด >0','Lower bound vs cash >0'),
  edgeCI:tr('ขอบล่างเทียบซื้อทุกสัปดาห์ >0','Lower bound vs unfiltered >0')
 }
 const head=(labels:string[])=><thead><tr>{labels.map(x=><th key={x}>{x}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">BTC · 57</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('สองกลยุทธ์ในแต่ละสภาพตลาด','Two strategies across BTC regimes')}</h1>
 <p>{tr('จำลองย้อนหลังจาก Binance Spot · ถือ 7 วัน · ไม่มีคำสั่งซื้อขาย','Binance Spot historical replay · 7-day holds · No orders')}</p></div></div>
 {!report||!panel?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{tr('ผ่านครบสามช่วง','Passed all three periods')} · {report.passed.length}/8 {report.passed.map(([id,k])=>states[id]+' / '+names[k]).join(', ')}</h2>
 <p>{tr('ใช้ผลตอบแทน BTC 28 วัน ณ ปิดวันอาทิตย์ UTC เกิน +5% คือขาขึ้น ต่ำกว่า −5% คือขาลง ที่เหลือคือแกว่งตัว','BTC 28-day return at Sunday UTC close. Above +5% is up, below −5% is down, otherwise sideways.')}</p>
 <div className="flex gap-2 flex-wrap my-4">{Object.entries(titles).map(([k,title])=>
 <button key={k} aria-pressed={k===key} className={k===key?'active':''} onClick={()=>choose(k)}>{title} {tr('เหรียญ','assets')}</button>)}</div>
 <p>{titles[key]} {tr('เหรียญ','assets')} · {panel.assets.map(x=>x.replace(/USDT$/,'')).join(', ')}</p>
 <div className="table-scroll"><table>{head([tr('ตลาด BTC','BTC'),tr('วิธี','Strategy'),tr('เทรด','Trades'),tr('สัปดาห์เข้า / ทั้งหมดในกลุ่ม','Active / regime weeks'),tr('ชนะ','Win rate'),tr('สุทธิสะสม','Cumulative net'),tr('ต้นทุน ×1.5','Costs ×1.5'),tr('ซื้อทุกเหรียญ','All assets'),tr('ขาดทุนสูงสุด','Max DD'),tr('ต่อเทรด','Per trade')])}
 <tbody>{rows.map(({id,row,rule,r})=><tr key={id+rule}><td>{states[id]}</td><td>{names[rule]}</td><td>{r.n}</td><td>{r.active} / {row.weeks}</td><td>{r.n?pct(r.wins/r.n):'—'}</td><td>{value(r.net)}</td><td>{value(r.stress)}</td><td>{value(row.base)}</td><td>{pct(r.dd)}</td><td>{value(r.perTrade)}</td></tr>)}</tbody></table></div>
 <p className="gold">{tr('หลายเหรียญอาจเข้าเทรดพร้อมกัน จำนวนเทรดจึงไม่เท่ากับจำนวนเหตุการณ์อิสระ ทุกแถวแบ่งเงินเท่ากันทุกเหรียญและถือเงินสดเมื่อข้าม เทียบกับซื้อทุกเหรียญเฉพาะสัปดาห์ในกลุ่มเดียวกัน','Entries can cluster. Trades are not independent observations. Equal slots stay in cash when skipped. The benchmark buys all eligible assets in the same regime weeks.')}</p>
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{tr('ความน่าเชื่อถือในช่วงที่เลือก','Evidence in selected period')}</h2>
 <p>{tr('ขอบล่างของผลตอบแทนเฉลี่ยต่อสัปดาห์ สุ่มซ้ำครั้งละ 4 สัปดาห์ 10,000 รอบ ปรับสำหรับ 48 การเปรียบเทียบ','Weekly mean lower bounds from 10,000 four-week block resamples adjusted for 48 comparisons.')}</p>
 <div className="table-scroll"><table>{head([tr('ตลาด BTC','BTC'),tr('วิธี','Strategy'),tr('ข้อมูลครบ','Coverage'),tr('เทียบเงินสด','vs cash'),tr('เทียบซื้อทุกเหรียญ','vs all assets'),tr('เกณฑ์ที่ไม่ผ่าน','Unmet criteria')])}
 <tbody>{rows.map(({id,row,rule,r})=><tr key={id+rule}><td>{states[id]}</td><td>{names[rule]}</td><td>{pct(row.coverage)}</td><td>{value(r.lower)}</td><td>{value(r.edge)}</td><td style={{whiteSpace:'normal',minWidth:220}}>{r.failed.map(x=>gates[x]).join(' · ')||tr('ผ่านช่วงนี้','Period passed')}</td></tr>)}</tbody></table></div>
 <details><summary>{tr('วิธีทดสอบและเกณฑ์ทั้งหมด','Method and criteria')}</summary>
 <p>{tr('กลับสู่ค่าเฉลี่ยเมื่อปิดต่ำกว่า SMA20 ลบ 2 ส่วนเบี่ยงเบนมาตรฐาน ทะลุแนวต้านเมื่อปิดเหนือจุดสูงสุด 20 วันก่อนหน้า เปิดวันอังคารถึงเปิดวันอังคารถัดไป ต้นทุนขาละ 0.15% หรือ 0.225% วัดขาดทุนจากยอดสูงสุดรายสัปดาห์','Mean reversion below SMA20 minus two standard deviations. Breakout above the previous 20 highs. Tuesday open to next Tuesday open. Costs per side 0.15% or 0.225%. Weekly peak-to-trough drawdown.')}</p>
 <p>{Object.values(gates).join(' · ')}</p></details>
 <p className="hint">{tr('ช่วงแรกใช้คนละชุดเหรียญกับสองช่วงหลัง ผลย้อนหลังไม่รับประกันกำไร','The earliest window uses different assets. Past performance does not guarantee profits.')}</p>
 </section></>}</main>
}
