import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './performance100.css'
import './phase108.css'
import './phase109.css'

type Result={n:number; wins:number; net:number; double:number; dd:number}
type Signals={n:number; wins:number; mean:number|null}
type Total={pair:Result[]; ci:number[]; features:Record<string,(number|null)[]>; kept:Signals; rejected:Signals}
type Study={version:number; missing:number; totals:Record<string,Total>
 folds:{year:number; train:number; threshold:number; signals:number; portfolios:Record<string,Result[]>}[]}

export default function Phase111(){
 const {language,setLanguage,format}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Study>()
 const [size,choose]=useState('0')
 const [failed,fail]=useState(false)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study111.json',{signal:c.signal,cache:'no-store'}).then(async r=>{
   if(!r.ok)throw Error()
   const x:Study=await r.json()
   if(x.version!==1||!x.totals?.['0']?.pair||!x.folds?.length)throw Error()
   if(!c.signal.aborted)set(x)
  }).catch(()=>{if(!c.signal.aborted)fail(true)})
  return ()=>c.abort()
 },[])
 const pct=(x:number|null)=>x===null?'—':format(x*100)+'%'
 const val=(x:number)=><b className={x>0?'positive':x<0?'negative':''}>{pct(x)}</b>
 const labels:Record<string,string>={
  volume:tr('ปริมาณ 5 นาทีเทียบค่าเฉลี่ย 24 ชม.','5m volume vs 24h average'),
  body:tr('สัดส่วนเนื้อแท่ง 5 นาที','5m body share'), wick:tr('สัดส่วนไส้บน','Upper wick share'),
  support:tr('เหนือจุดต่ำสุด 24 ชม.','Above 24h low'), resistance:tr('ระยะถึงจุดสูงสุด 24 ชม.','Gap to 24h high'),
  trend:tr('ผลตอบแทน 7 วัน','7d return'),vol:tr('ความผันผวนรายวัน 20 วัน','20d daily volatility'),btc:tr('ผลตอบแทน BTC 1 วัน','BTC 1d return')}
 const total=data?.totals[size]
 const head=(titles:string[])=><thead><tr>{titles.map(t=><th key={t}>{t}</th>)}</tr></thead>
 const row=(period:string,r:Result,i:number)=><tr key={period+i}><td>{period} · {i?tr('คัดแล้ว','Filtered'):tr('เดิม','Base')}</td>
  <td>{r.n}</td><td>{r.n?pct(r.wins/r.n):'—'}</td><td>{val(r.net)}</td><td>{pct(r.dd)}</td><td>{val(r.double)}</td></tr>
 return <main className="offline108 study109">
  <header className="desk-row"><div><small>PAPER DESK · 111</small><h1>{tr('คัดจุดเข้าเทรด','Entry quality filter')}</h1></div>
  <button onClick={()=>setLanguage(language==='th'?'en':'th')}>{language==='th'?'English':'ไทย'}</button></header>
  <a href={'?study=110&lang='+language}>← 110 · Top 3 vs Top 5</a>
  <div><a href={'?study=112&lang='+language}>112 · {tr('ทดสอบข้ามเหรียญ','Cross-asset check')} →</a></div>
  <p>{tr('ย้อนหลัง · ม.ค. 2023 – ก.ค. 2025 · ทุนจำลอง 10,000 USDT · ยังไม่ใช้ส่งคำสั่ง','Historical · Jan 2023 – Jul 2025 · 10,000 simulated USDT · No orders')}</p>
  <div className="desk-row">{['0','3','5'].map(k=><button key={k} aria-pressed={size===k} onClick={()=>choose(k)}>{k==='0'?tr('ทั้ง 40 เหรียญ','All 40 coins'):'Top '+k}</button>)}</div>
  {total&&data?<section className="panel panel-pad lab100">
   <h2>{tr('ผลสะสมหลังต้นทุน','Cumulative net return')} · {val(total.pair[0].net)} → {val(total.pair[1].net)}</h2>
   <div className="rank100"><table>{head([tr('ช่วง','Period'),tr('เทรด','Trades'),tr('ชนะ','Win rate'),tr('สุทธิ','Net'),tr('ขาดทุนสูงสุดรายวัน','Daily max DD'),tr('ต้นทุนสองเท่า','2× costs')])}
   <tbody>{total.pair.map((r,i)=>row(tr('รวม','Total'),r,i))}
   {data.folds.flatMap(f=>f.portfolios[size].map((r,i)=>row(String(f.year),r,i)))}</tbody></table></div>
   <p>{tr('ผลต่างหลังคัดเทียบเดิม · ช่วง 95%','Filtered minus base · 95% interval')} {format(total.ci[0]*100)} {tr('ถึง','to')} {format(total.ci[2]*100)} {tr('จุดเปอร์เซ็นต์','percentage points')}</p>
   <p className="hint">{tr('สุ่มช่วง 7 วันพร้อมกันทั้งคู่ 2,000 รอบ หากคร่อมศูนย์ยังสรุปความได้เปรียบไม่ได้ ปี 2025 มีเพียง 7 เดือน ข้อมูลเคยผ่านการวิจัยแล้ว','2,000 paired 7-day block resamples. An interval spanning zero leaves the advantage uncertain. Only seven months in 2025. Previously reviewed data.')}</p>
   <h2>{tr('สัญญาณก่อนจำกัดเงินทุน','Signals before capital limits')}</h2>
   <div className="rank100"><table>{head([tr('กลุ่ม','Group'),tr('จำนวน','Count'),tr('ชนะ','Win rate'),tr('เฉลี่ยสุทธิต่อสัญญาณ','Mean net per signal')])}
   <tbody>{[total.kept,total.rejected].map((s,i)=><tr key={i}><td>{i?tr('ตัดออก','Rejected'):tr('ผ่าน','Kept')}</td><td>{s.n}</td><td>{s.n?pct(s.wins/s.n):'—'}</td><td>{pct(s.mean)}</td></tr>)}</tbody></table></div>
   <h2>{tr('ค่ามัธยฐานก่อนเข้า · ทุกสัญญาณในกลุ่ม','Pre-entry medians · all signals in selected group')}</h2>
   <div className="rank100"><table>{head([tr('ปัจจัย','Feature'),tr('กำไรสุทธิ','Net wins'),tr('ไม่กำไร','Non-wins')])}
   <tbody>{Object.entries(total.features).map(([k,values])=><tr key={k}><td>{labels[k]}</td>{values.map((v,i)=><td key={i}>{k==='volume'&&v!==null?format(v)+'×':pct(v)}</td>)}</tr>)}</tbody></table></div>
   <details><summary>{tr('ชุดฝึกและเกณฑ์คะแนน','Training and score thresholds')}</summary>
    <p>{tr('ฝึก Logistic Regression จากทั้ง 40 เหรียญตั้งแต่ปี 2022 ถึงก่อนปีทดสอบ เว้น 72 ชม. ท้ายช่วง ใช้เกณฑ์อัตราชนะชุดฝึกบวก 5 จุดเปอร์เซ็นต์ คะแนนไม่รับประกันผล','Logistic regression trained across 40 coins from 2022 through the prior year. A 72h purge precedes each boundary. Cutoff is training win rate plus 5 percentage points. Scores are not guarantees.')}</p>
    {data.folds.map(f=><p key={f.year}>{f.year} · {tr('ฝึก','Train')} {f.train} · {tr('เกณฑ์','Cutoff')} {pct(f.threshold)} · {tr('ทดสอบรวม','All test signals')} {f.signals}</p>)}
    <p>{tr('สัญญาณข้อมูลขาดทั้งชุด','Missing inputs across the full sample')} · {data.missing}</p>
   </details>
  </section>:<p>{failed?tr('ไม่พบรายงานในเครื่อง ดูวิธีสร้างใน README.th.md','Local report unavailable. See README.md.'):tr('กำลังโหลด…','Loading…')}</p>}
 </main>
}
