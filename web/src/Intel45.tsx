import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Test={key:string;n:number;kept:number;base:number;filtered:number;delta:number;stress:number;win:number|null;denied:number|null;ci:number[]|null;turns:number[];avoided:number[]}
type Market={latest:null|{at:number;flow:number|null;book:number;spread:number};tests:Test[]}
type News={n:number;total:number;before:number;after:number;prior:number;risk:number}
type Report={at:number;weekly:Test[];markets:Record<string,Market>;news:Record<string,News>}

export default function Intel45(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>()
 useEffect(()=>{
  const c=new AbortController()
  let timer:number
  async function refresh(){
   try{
    const r=await fetch('/api/intel45',{cache:'no-store',signal:c.signal})
    if(!r.ok)throw Error()
    const report=await r.json()
    if(!c.signal.aborted)set(report)
   }catch{if(!c.signal.aborted)set(null)}
   if(!c.signal.aborted)timer=window.setTimeout(refresh,60000)
  }
  refresh()
  return ()=>{c.abort();clearTimeout(timer)}
 },[])
 const pct=(v?:number|null)=>v==null?'—':f(v*100,3)+'%'
 const labels:Record<string,string>={fear:'Fear & Greed < 75',funding:'Funding ≤ 0.01%',oi:'Open interest ↑',ratio:'Long/Short ≤ 1.5',flow:'Order flow ≥ 20%',book:'Book ≥ 20%',spread:'Spread ≤ 1 bp'}
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const missing=tr('ข้อมูลไม่พร้อม','Unavailable')
 const table=(rows:Test[],weekly=false)=><div className="table-scroll"><table>
 {head([tr('ตัวกรอง','Filter'),tr('เข้า / ทั้งหมด','Kept / total'),tr('เดิม','Base'),tr('กรองแล้ว','Filtered'),tr('ผลต่าง','Difference'),tr('ผลต่างต้นทุน ×1.5','Diff at 1.5× fees'),tr('ชนะเมื่อเข้า','Kept wins'),tr('ชนะที่พลาด','Skipped wins'),...weekly?['95% CI',tr('กลับลง · เข้า','Reversal · kept'),tr('กลับลง · ข้าม','Reversal · skipped')]:[]])}
 <tbody>{rows.map(r=><tr key={r.key}><td>{labels[r.key]} {r.key==='fear'&&<a className="h-up underline" href="https://alternative.me/crypto/fear-and-greed-index/" target="_blank" rel="noreferrer">Alternative.me ↗</a>}</td>
 {!r.n?<td colSpan={weekly?10:7}>{missing}</td>:<>
 <td>{r.kept} / {r.n}</td><td>{pct(r.base)}</td><td className={r.filtered<0?'text-red-400':''}>{pct(r.filtered)}</td>
 <td>{pct(r.delta)}</td><td>{pct(r.stress)}</td><td>{pct(r.win)}</td><td>{pct(r.denied)}</td>
 {weekly&&<><td>{r.ci?r.ci.map(v=>pct(v)).join(' … '):'—'}</td><td>{r.turns.join(' / ')}</td><td>{r.avoided.join(' / ')}</td></>}</>}
 </tr>)}</tbody></table></div>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">MARKET · 45</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('ข้อมูลตลาดช่วยคัดจังหวะได้ไหม','Do market filters help?')}</h1>
 <p>{tr('วิจัยเท่านั้น · ไม่มีคำสั่งซื้อขาย · ภาพ ณ','Research only · No orders · Snapshot')} {data&&time(data.at)}</p></div></div>
 {!data?<p>{data===null?missing:'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{tr('แรงซื้อขายและสภาพคล่องล่าสุด','Latest pressure and liquidity')}</h2>
 <p>{tr('เมื่อเก็บภาพ ข้อมูลต้องอายุไม่เกิน 90 วินาที · ค่าบวกหมายถึงฝั่งซื้อเด่น · Book คือคำสั่งที่ตั้งไว้และอาจถูกยกเลิก','Within 90s at snapshot time · Positive means buy pressure · Resting book orders can be cancelled')}</p>
 <div className="table-scroll"><table>{head(['Binance Spot',tr('เวลาตัวอย่าง','Observed'),'Order flow','Book','Spread (bp)',tr('ข้อสังเกต','Observation')])}
 <tbody>{Object.entries(data.markets).map(([s,{latest:x}])=><tr key={s}><td>{s}</td>{!x?<td colSpan={5}>{missing}</td>:<>
 <td>{time(x.at)}</td><td>{pct(x.flow)}</td><td>{pct(x.book)}</td><td>{f(x.spread,3)}</td>
 <td className="gold">{x.spread>1?tr('สเปรดเกิน 1 bp','Spread above 1 bp'):x.flow==null?missing:x.flow>=.2&&x.book>=.2?tr('แรงซื้อทั้งสองด้าน','Both buy measures elevated'):x.flow*x.book<0?tr('แรงซื้อขายกับ Book สวนทาง','Flow and book disagree'):tr('แรงซื้อยังไม่ครบสองเงื่อนไข','Buy criteria incomplete')}</td></>}</tr>)}</tbody></table></div>
 <p className="hint">{tr('อ่านตารางด้านล่างจากผลสุทธิเฉลี่ยต่อโอกาส ข้ามเท่ากับถือเงินสด 0% ผลต่างบวกอาจยังขาดทุนได้ ดูจำนวนครั้งที่เข้าด้วย','Tables show mean net per opportunity. Skips earn 0%. A positive difference can still mean a loss. Check trade counts.')}</p>
 </section>
 <section className="panel panel-pad"><h2>BTC · {tr('ถือ 7 วัน','7-day holding')} · 04 Jul 2022 – 24 Jun 2024 UTC</h2>
 <p>{tr('ใช้ข้อมูลวันเสาร์ เข้าเช้าวันจันทร์ 00:00 UTC ออกจันทร์ถัดไป ต้นทุนขาละ 0.15% · ทดสอบแยกทีละตัว','Saturday inputs. Monday 00:00 UTC to next Monday. 0.15% per side. Each filter tested separately.')}</p>
 {data.weekly.length?table(data.weekly,true):missing}
 <p className="hint">{tr('กลับลง = จำนวนครั้งที่ราคาลดลงระหว่างถือ / จำนวนครั้งที่ 7 วันถึงวันเสาร์ราคาขึ้น · CI คือช่วงประมาณผลต่างด้วย bootstrap กลุ่มละ 4 สัปดาห์ หากคร่อมศูนย์ยังสรุปไม่ได้','Reversal = falling holding periods / prior advances over seven days through Saturday. Four-week bootstrap intervals spanning zero are inconclusive.')}</p>
 <p className="gold">{tr('ข้อมูลย้อนหลังใช้ซ้ำ ไม่ทราบเวลาเผยแพร่ดัชนีเดิมแน่ชัด ยังใช้ยืนยันผลในอนาคตไม่ได้','Reused history. Original index release times unverified. Future performance remains unknown.')}</p></section>
 <section className="panel panel-pad"><h2>{tr('ถือ 5 นาที · ข้อมูลในเครื่อง 7 วันล่าสุด','Five-minute holds · Last seven days on this computer')}</h2>
 <p>{tr('เข้าในตัวอย่างถัดไป จำลอง 1,000 USDT ตามความลึกจริง ค่าธรรมเนียมขาละ 0.10% · ตัดช่วงขาดและความลึกไม่พอ','Next observation entry. 1,000 USDT using recorded depth, 0.10% fee each side. Gaps and insufficient depth excluded.')}</p>
 {Object.entries(data.markets).map(([s,m])=><div key={s}><h3 className="mt-4 font-bold">{s}</h3>{m.tests.length?table(m.tests):missing}</div>)}</section>
 <section className="panel panel-pad"><h2>{tr('ข่าวเศรษฐกิจ · 90 วันล่าสุด','Economic releases · Last 90 days')}</h2>
 <p>{tr('เปรียบเทียบ 60 นาทีก่อนและหลังพบข่าวกับเวลาเดียวกันของวันก่อน ต้นทุนขาละ 0.15% · ช่วงแกว่งที่เพิ่มวัดจากช่วงหลังลบวันก่อน','60 minutes before and after local receipt vs previous day at the same time. 0.15% per side. Extra range is post-event range minus previous day range.')}</p>
 {!Object.keys(data.news).length?missing:<div className="table-scroll"><table>{head(['Binance Spot',tr('ครบ / เหตุการณ์','Paired / events'),tr('ก่อน','Before'),tr('หลัง','After'),tr('วันก่อน','Prior day'),tr('ช่วงแกว่งที่เพิ่ม','Extra range')])}
 <tbody>{Object.entries(data.news).map(([s,r])=><tr key={s}><td>{s}</td><td>{r.n} / {r.total}</td>{r.n?[r.before,r.after,r.prior,r.risk].map((n,i)=><td key={i}>{pct(n)}</td>):<td colSpan={4}>{tr('ยังไม่มีคู่ข้อมูลครบ','No complete pairs yet')}</td>}</tr>)}</tbody></table></div>}
 </section></>}
 </main>
}
