import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Plans={status:string;closed:number;active:number;mean:number|null;stress:number|null;ci:number[]|null;
 wins:number;interrupted:number;invalid:number;pending:number;last:number|null;holds:number;waiting:number;cancelled:number}
type BTC={coverage:number|null;gap:number;first:number|null;last:number|null;rows:{
 key:string;net:number;drawdown:number;fills:number;cost:number;excess:number}[]}
type Report={stop:number;plans:Plans|null;btc:BTC|null}
type Study={at:number;start:number;rules:{checkpoints:number[];minClosed:number;minDays:number};
 current:Report;reports:Record<number,Report>}
const day=86400000

export default function Forward37(){
 const {language,setLanguage,timestamp:time,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Study|null>(),[selected,pick]=useState(0)
 useEffect(()=>{
  const c=new AbortController()
  let id=0
  async function read(){
   try{
    const r=await fetch('/api/forward37',{cache:'no-store',signal:AbortSignal.any([c.signal,AbortSignal.timeout(10000)])})
    if(!r.ok)throw Error()
    const value=await r.json()
    if(!c.signal.aborted)set(value)
   }catch{if(!c.signal.aborted)set(null)}
   if(!c.signal.aborted)id=window.setTimeout(read,60000)
  }
  void read()
  return ()=>{c.abort();clearTimeout(id)}
 },[])
 const report=selected?data?.reports[selected]:data?.current
 const p=report?.plans,b=report?.btc
 const unavailable=tr('ข้อมูลไม่พร้อม','Unavailable')
 const names:Record<string,string>={
  collecting:tr('กำลังเก็บข้อมูล','Collecting evidence'),incomplete:tr('หลักฐานไม่ครบ','Insufficient evidence'),
  positive:tr('ผ่านเกณฑ์วิจัยรอบนี้','Met study criteria'),unproven:tr('ยังยืนยันผลบวกไม่ได้','Positive result unproven')}
 const cash=(v:number|null)=>v==null?'—':f(v,3)
 const pct=(v:number|null)=>v==null?'—':f(v*100,2)+'%'
 const stamp=(v:number|null)=>v?time(v):'—'
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">FORWARD · 37</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>Phase 37 · {tr('ผลทดลองตลาดสด','Forward testing')}</h1>
 <p>{tr('แยกจากการทดลองเดิม · เงินจำลองเท่านั้น · ตรวจทุก 5 นาที','Separate study · Paper only · Checked every 5 minutes')}</p></div>
 {data&&<span className={Date.now()-data.at>600000?'gold':'hint'}>{tr('ตรวจล่าสุด','Last check')} {time(data.at)}</span>}</div>
 {!data||!report?<p>{data===null?unavailable:'…'}</p>:<>
 <section className="panel panel-pad">
 <div className="desk-row flex-wrap"><b>{time(data.start)} → {time(data.start+90*day)}</b>
 {[0,...data.rules.checkpoints].map(d=><button key={d} disabled={!!d&&!data.reports[d]} aria-pressed={selected===d}
 title={d?time(data.start+d*day):''} className={'border rounded-md px-3 py-2 disabled:opacity-50 '+(selected===d?'h-up bg-teal-950':'border-slate-700')}
 onClick={()=>pick(d)}>{d?tr('วันที่ ','Day ')+d:tr('ล่าสุด','Latest')}</button>)}</div>
 <progress className="w-full accent-teal-400" value={report.stop-data.start} max={90*day}/>
 <p>{tr('ตัดยอด','Cutoff')} {time(report.stop)} · {tr('สรุปผลเมื่อครบ 90 วันเท่านั้น','Final evaluation on day 90 only')}</p>
 {data.rules.checkpoints.some(d=>data.current.stop>=data.start+d*day&&!data.reports[d])&&<p className="gold">{tr('รอต้นทางเพื่อบันทึกผลตามกำหนด','Checkpoint awaiting source recovery')}</p>}
 </section>
 <section className="panel panel-pad">
 <div className="desk-row flex-wrap"><h2>{tr('ผลหลัก · แผนที่ยืนยันแล้ว','Primary · Confirmed plans')}</h2>
 <span className="gold">{p?names[p.status]:unavailable}</span><a className="ms-auto" href="http://127.0.0.1:8798/">Phase 35 ↗</a></div>
 {p&&<>
 <div className="hz-grid">{[
 [tr('ปิดแล้ว / ขั้นต่ำ','Closed / minimum'),p.closed+' / '+data.rules.minClosed],
 [tr('วันที่มีแผนปิด / ขั้นต่ำ','Exit days / minimum'),p.active+' / '+data.rules.minDays],
 [tr('สุทธิเฉลี่ยต่อแผน','Mean net per plan'),cash(p.mean)],
 [tr('เมื่อต้นทุนเพิ่ม 50%','With 50% higher costs'),cash(p.stress)]
 ].map(([title,v])=><div key={title} className="py-3"><p className="hint">{title}</p><strong className="text-xl">{v}</strong></div>)}</div>
 <p>{tr('ช่วงความเชื่อมั่น 95% ของค่าเฉลี่ย','95% interval for mean')} · {p.ci?p.ci.map(cash).join(' … '):'—'} USDT · {tr('ชนะ','Wins')} {p.wins} / {p.closed}</p>
 <p>{tr('ถืออยู่','Open')} {p.pending} · {tr('ขาดช่วง','Interrupted')} {p.interrupted} · {tr('หลักฐานผิดปกติ','Invalid')} {p.invalid} · {tr('รอยืนยัน','Waiting')} {p.waiting} · {tr('ยกเลิกหรือหมดอายุ','Cancelled or expired')} {p.cancelled} · HOLD {p.holds}</p>
 <p className="hint">{tr('เหตุการณ์ล่าสุด','Last event')} {stamp(p.last)} · {tr('ต้องครบทั้งสองขั้นต่ำ ขอบล่างและค่าเฉลี่ยหลังเพิ่มต้นทุนต้องเป็นบวก ไม่มีแผนค้างหลังเข้า ขาดช่วง หรือหลักฐานผิดปกติ','Both minimums, positive lower bound and stressed mean, no open positions, interruptions or invalid evidence required.')}</p>
 </>}
 </section>
 <section className="panel panel-pad">
 <div className="desk-row"><h2>{tr('เปรียบเทียบพอร์ต BTC','BTC portfolio comparison')}</h2><a className="ms-auto" href="http://127.0.0.1:8793/">Phase 30 ↗</a></div>
 {!b?<p>{unavailable}</p>:<>
 <p>{tr('นาทีที่มีข้อมูล','Minute coverage')} {pct(b.coverage)} · {tr('ขาดนานสุด (นาที)','Longest gap (min)')} {b.gap} · {stamp(b.first)} → {stamp(b.last)}</p>
 {!b.rows.length?<p>{tr('รอข้อมูลจริงอย่างน้อย 2 นาที','Waiting for two observed minutes')}</p>:
 <div className="table-scroll"><table><thead><tr>{[tr('พอร์ต','Account'),tr('สุทธิ','Net'),tr('เทียบถือ (จุด %)','vs hold (pp)'),tr('ลดลงสูงสุด','Max drawdown'),tr('จำนวนซื้อขาย','Fills'),tr('ต้นทุน','Cost')+' USDT'].map(x=><th key={x}>{x}</th>)}</tr></thead>
 <tbody>{b.rows.map(r=><tr key={r.key}><td>{r.key}</td><td>{pct(r.net)}</td><td>{f(r.excess*100,2)}</td><td>{pct(r.drawdown)}</td><td>{r.fills}</td><td>{cash(r.cost)}</td></tr>)}</tbody></table></div>}
 <p className="hint">{tr('ใช้เฉพาะนาทีที่สังเกตได้ เทียบซื้อแล้วถือในโหมดเดียวกัน ช่วงที่ขาดอาจซ่อนการขาดทุน','Observed minutes only, relative to buy and hold in the same mode. Gaps can hide losses.')}</p>
 </>}
 </section></>}
 </main>
}
