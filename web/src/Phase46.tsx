import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Strategy={trades:number;mean:number;stress:number;total:number;drawdown:number;win:number|null}
type Regime={up:boolean;calm:boolean;n:number;trades:number;base:number;filtered:number}
type Result={n:number;total:number;strategies:Record<string,Strategy>;regimes:Regime[];ci:number[]|null;trendCI:number[]|null;supported?:boolean}
type Study={at:number;start:number;end:number;days:number;available:boolean;due:number;n:number;final:Result|null}
type Report={forward:Study|null;history:{early:Result;late:Result}|null}

export default function Phase46(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>()
 const [tab,choose]=useState<'early'|'late'|'final'>('late')
 useEffect(()=>{
  const c=new AbortController()
  let timer:number
  async function refresh(){
   try{
    const r=await fetch('/api/phase46',{cache:'no-store',signal:c.signal})
    if(!r.ok)throw Error()
    const report=await r.json()
    if(!c.signal.aborted)set(report)
   }catch{if(!c.signal.aborted)set(null)}
   if(!c.signal.aborted)timer=window.setTimeout(refresh,60000)
  }
  refresh()
  return ()=>{c.abort();clearTimeout(timer)}
 },[])
 const pct=(v:number|null,places=2)=>v==null?'—':f(v*100,places)+'%'
 const value=(v:number,places=2)=><span className={v<0?'text-red-400':v>0?'h-up':''}>{pct(v,places)}</span>
 const interval=(v:number[]|null)=>v?v.map(x=>pct(x,3)).join(' … '):'—'
 const labels:Record<string,string>={cash:tr('เงินสด','Cash'),all:tr('ซื้อและขายใหม่ทุกวัน','Daily round trip'),trend:tr('แนวโน้ม','Trend'),combined:tr('กฎผสม','Combined')}
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const fw=data?.forward
 const result=tab==='final'?fw?.final:data?.history?.[tab]
 const missing=tr('ข้อมูลไม่พร้อม','Unavailable')
 const periods={early:'01 Jul 2022 – 30 Jun 2024',late:'01 Jul 2024 – 31 Jul 2025',final:tr('ผล 180 วัน','180-day result')}
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">BTC / USDT · 46</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('เข้าเทรดหรือถือเงินสด','Trade or hold cash')}</h1>
 <p>{tr('จำลองถือ BTC 24 ชม. · วิจัยเท่านั้น · ไม่มีคำสั่งซื้อขาย','24-hour BTC replay · Research only · No orders')}</p></div></div>
 {!data?<p>{data===null?missing:'…'}</p>:<>
 <section className="panel panel-pad">
 <div className="flex flex-wrap items-center justify-between gap-2">
 <h2>{tr('การทดสอบใหม่ 180 วัน','New 180-day study')}</h2>
 <strong className="gold">{!fw||!fw.available?missing:fw.final?fw.final.supported?tr('ผ่านเกณฑ์วิจัย','Research criteria met'):tr('ไม่ผ่านเกณฑ์วิจัย','Research criteria unmet'):tr('ยังไม่เปิดผล','Results sealed')}</strong></div>
 {fw&&<>
 <p>{tr('เริ่ม','Start')} {time(fw.start)} · {tr('เปิดผลได้ตั้งแต่','Release from')} {time(fw.end)}</p>
 <div className="my-3 h-2 rounded bg-slate-700 overflow-hidden"><div className="h-full bg-emerald-400" style={{width:(100*fw.n/fw.days)+'%'}}/></div>
 <p>{tr('ข้อมูลครบ','Complete')} {fw.n} / {fw.days} · {tr('ครบกำหนดแล้ว','Due')} {fw.due} · {tr('ข้อมูลขาด','Missing')} {fw.due-fw.n} · {tr('ตรวจล่าสุด','Checked')} {time(fw.at)}</p></>}
 <p className="hint">{tr('ใช้ข้อมูลในเครื่อง ต้องมีแรงซื้อขายครบทุกนาที 17:00–18:00 น. ไทย ถ้าปิดเครื่องช่วงนี้อาจเสียตัวอย่างของวันนั้น ระบบตรวจทุก 15 นาทีเมื่อศูนย์วิจัยทำงาน','Requires all 60 minutes of observed flow from 10:00 to 11:00 UTC. Offline gaps can cost a sample. Checked every 15 minutes while the research service runs.')}</p>
 </section>
 <section className="panel panel-pad">
 <h2>{tr('เปรียบเทียบผลหลังหักต้นทุน','Net performance comparison')}</h2>
 <div className="my-3 flex flex-wrap gap-2">{(['early','late','final'] as const).map(k=><button key={k} disabled={k==='final'&&!fw?.final} aria-pressed={k===tab} className={k===tab?'!text-emerald-300 !border-emerald-400':'disabled:opacity-50'} onClick={()=>choose(k)}>{periods[k]}</button>)}</div>
 {tab!=='final'&&<p className="gold">{tr('ข้อมูลย้อนหลังเคยใช้ในงานอื่นแล้ว แยกจากการทดสอบใหม่','Historical data reused across studies. Separate from the new test.')}</p>}
 {!result?.n?<p>{missing}</p>:<>
 <p>{tr('ใช้วันเดียวกันทุกวิธี','Matched dates')} {result.n} / {result.total} · {tr('ข้ามวันข้อมูลขาด · วันถือเงินสดได้ 0%','Gaps excluded · Cash earns 0%')}</p>
 <div className="table-scroll"><table>{head([tr('วิธี','Rule'),tr('เทรด','Trades'),tr('ชนะ','Wins'),tr('สุทธิสะสม','Compounded'),tr('ลดลงสูงสุด','Max drawdown'),tr('เฉลี่ยต่อวัน','Daily mean'),tr('เฉลี่ยเมื่อต้นทุน ×1.5','Mean at 1.5× costs')])}
 <tbody>{Object.entries(result.strategies).map(([k,s])=><tr key={k}><td className={k==='combined'?'h-up':''}>{labels[k]}</td><td>{s.trades}</td><td>{pct(s.win)}</td><td>{value(s.total)}</td><td>{pct(s.drawdown)}</td><td>{value(s.mean,3)}</td><td>{value(s.stress,3)}</td></tr>)}</tbody></table></div>
 <p className="mt-3">{tr('ช่วงความเชื่อมั่น 95% ของผลต่างเฉลี่ยรายวัน · กฎผสมเทียบกับ','95% interval for daily mean difference · Combined vs')}</p>
 <p>{labels.all} <strong>{interval(result.ci)}</strong> · {labels.trend} <strong>{interval(result.trendCI)}</strong></p>
 <p className="hint">{tr('ถ้าช่วงคร่อมศูนย์ ยังสรุปไม่ได้ว่ากฎผสมช่วยเพิ่มผลตอบแทน','Intervals crossing zero leave the improvement uncertain.')}</p>
 </>}
 </section>
 {!!result?.n&&<section className="panel panel-pad"><h2>{tr('ผลเฉลี่ยต่อวันแยกตามสภาพตลาด','Mean daily return by regime')}</h2>
 <div className="table-scroll"><table>{head([tr('แนวโน้ม 7 วัน','7-day trend'),tr('ความผันผวน','Volatility'),tr('เข้า / วัน','Trades / days'),labels.all,labels.combined])}
 <tbody>{result.regimes.map(r=><tr key={String(r.up)+r.calm}><td>{r.up?tr('ขึ้น','Up'):tr('ทรงตัวหรือลง','Flat or down')}</td><td>{r.calm?tr('ปกติหรือต่ำ','Normal or low'):tr('สูง','High')}</td><td>{r.trades} / {r.n}</td><td>{value(r.base,3)}</td><td>{value(r.filtered,3)}</td></tr>)}</tbody></table></div></section>}
 <section className="panel panel-pad"><h2>{tr('กฎที่กำหนดไว้ล่วงหน้า','Fixed rules')}</h2>
 <p>{tr('ต้องเป็นขาขึ้นใน 7 วัน และความผันผวน 24 ชม. ไม่เกินระดับ 7 วัน หรือมีแรงซื้อสุทธิในชั่วโมงสุดท้ายของข้อมูล โดยกรณีแรงซื้อก็ต้องเป็นขาขึ้นเช่นกัน','Require a positive seven-day return plus either 24-hour volatility at or below the seven-day level or positive last-hour taker flow.')}</p>
 <p>{tr('เว้น 1 ชั่วโมงหลังแท่งปิด เข้า 19:00 น. ไทย ขายวันถัดไปเวลาเดิม คิดต้นทุนขาละ 0.15% แม้เข้าซ้ำ','One-hour gap after close. Enter 12:00 UTC and exit 24 hours later. Charge 0.15% per side even on re-entry.')}</p>
 <p className="hint">{tr('เกณฑ์ 180 วัน · ข้อมูลครบ ≥ 90% เข้า ≥ 50 ครั้ง ช่วงความเชื่อมั่นทั้งสองอยู่เหนือศูนย์ ชนะทุกวิธีเมื่อเพิ่มต้นทุน และขาดทุนสูงสุดจากจุดสูงสุดไม่แย่กว่าซื้อขายทุกวัน','180 days · ≥90% coverage, ≥50 entries, both intervals above zero, best stressed mean and drawdown no worse than daily trading.')}</p>
 </section></>}
 </main>
}
