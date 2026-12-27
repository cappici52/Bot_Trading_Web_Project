import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Stats={trades:number;stops:number;costs:number;win:number|null;net:number;stress:number;dd:number;up:number|null;down:number|null}
type Panel={n:number;total:number;stats:Record<string,Stats>;intervals:Record<string,number[]>}
type Report={early:Panel;late:Panel}

export default function Phase48(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report|null>()
 const [period,select]=useState<keyof Report>('late')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/phase48',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const pct=(x:number|null,p=2)=>x==null?'—':f(x*100,p)+'%'
 const value=(x:number)=><span className={x<0?'text-red-400':x>0?'h-up':''}>{pct(x)}</span>
 const labels:Record<string,string>={passive:tr('ซื้อแล้วถือ','Buy and hold'),trend7:tr('แนวโน้ม 7 วัน','7-day trend'),trend14:tr('แนวโน้ม 14 วัน','14-day trend'),trend28:tr('แนวโน้ม 28 วัน','28-day trend'),trailing:'Trailing 8%',atr:'3 × ATR(14h)'}
 const periods={early:'01 Jul 2022 – 30 Jun 2024',late:'01 Jul 2024 – 31 Jul 2025'}
 const r=report?.[period]
 const rows=Object.entries(r?.stats??{})
 const scale=Math.max(.01,...rows.map(([,s])=>Math.abs(s.net)))
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">BTC / USDT · 48</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('เปรียบเทียบจุดขาย BTC','BTC exit rules')}</h1>
 <p>{tr('สัญญาณเข้าจาก Phase 46 · ทดสอบย้อนหลังเท่านั้น · ไม่มีคำสั่งซื้อขาย','Phase 46 entries · Historical replay only · No orders')}</p></div></div>
 <div className="flex flex-wrap mb-4 gap-2">{(['early','late'] as const).map(k=><button key={k} aria-pressed={period===k} className={period===k?'!text-emerald-300 !border-emerald-400':''} onClick={()=>select(k)}>{periods[k]}</button>)}</div>
 {!r?<p>{report===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{tr('ผลตอบแทนสุทธิสะสม','Compounded net return')}</h2>
 <p>{tr('วันที่ข้อมูลครบ','Matched days')} {r.n} / {r.total} · {tr('ปิดสถานะเมื่อสิ้นสุดแต่ละช่วงข้อมูลต่อเนื่อง','Positions close at the end of each continuous segment')}</p>
 <div className="my-4 space-y-3">{rows.map(([k,v])=><div key={k} className="grid grid-cols-[7rem_1fr_5rem] sm:grid-cols-[10rem_1fr_6rem] gap-2 items-center">
 <span>{labels[k]}</span><div className="relative h-3 rounded bg-slate-800" aria-hidden="true">
 <div className="absolute left-1/2 h-full border-l border-slate-400"/>
 <div className={'absolute h-full rounded-sm '+(v.net<0?'bg-rose-400':k==='passive'?'bg-sky-400':'bg-emerald-400')} style={{width:Math.abs(v.net)*50/scale+'%',left:50+Math.min(v.net,0)*50/scale+'%'}}/></div>
 <strong className="text-right">{value(v.net)}</strong></div>)}</div>
 <p className="hint">{tr('กฎแนวโน้มประเมินทุกวันเวลา 19:00 น. ไทย ขายเมื่อผลตอบแทนย้อนหลังตามจำนวนวันที่เลือกไม่เป็นบวก','Trend rules check daily at 12:00 UTC and exit when the return over the selected lookback is zero or negative.')}</p>
 <p className="hint">{tr('จุดหยุดเลื่อนตามราคาสูงสุด ห่าง 8% หรือ 3 เท่าของ ATR เฉลี่ย 14 ชั่วโมง ปรับหลังแท่งปิดเท่านั้น หากเปิดต่ำกว่าจุดหยุดใช้ราคาเปิด การขายจริงอาจได้ราคาต่างออกไป','Stops trail the peak by 8% or three times the 14-hour average true range. Update after close only. Gaps below the stop use the opening price. Actual fills may differ.')}</p>
 </section>
 <section className="panel panel-pad"><h2>{tr('ความเสี่ยงและต้นทุน','Risk and costs')}</h2>
 <div className="table-scroll"><table>{head([tr('วิธี','Rule'),tr('เทรด','Trades'),tr('ชนจุดหยุด','Stop hits'),tr('ชนะ','Win rate'),tr('ต้นทุน USDT','Costs USDT'),tr('สุทธิ','Net'),tr('สุทธิเมื่อต้นทุน ×1.5','Net at 1.5× costs'),tr('ลดลงสูงสุด','Max drawdown')])}
 <tbody>{rows.map(([k,v])=><tr key={k}><td>{labels[k]}</td><td>{v.trades}</td><td>{v.stops}</td><td>{pct(v.win)}</td><td>{f(v.costs*10000,2)}</td><td>{value(v.net)}</td><td>{value(v.stress)}</td><td>{pct(v.dd)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ทุนจำลอง 10,000 USDT ต้นทุนขาละ 0.15% และ 0.225% เมื่อเพิ่มต้นทุน วัดการลดลงจากยอดสูงสุดด้วยมูลค่าปลายวัน','10,000 USDT initial balance. Charge 0.15% or 0.225% per side. Drawdown uses daily liquidation values.')}</p></section>
 <section className="panel panel-pad"><h2>{tr('เทียบกับซื้อแล้วถือในวันขึ้นและลง','Performance relative to buy and hold')}</h2>
 <p>{tr('เทียบผลรวมผลตอบแทนรายวันในวันที่พอร์ตซื้อแล้วถือขึ้นหรือลง วันขึ้นยิ่งสูงยิ่งดี วันลงยิ่งต่ำยิ่งเสียหายน้อย','Ratio of summed returns on positive and negative benchmark days. Higher is better on up days. Lower limits losses on down days.')}</p>
 <div className="table-scroll"><table>{head([tr('วิธี','Rule'),tr('วันขึ้น','Up capture'),tr('วันลง','Down capture'),tr('ช่วงผลต่างเฉลี่ยรายวัน 95%','95% daily difference interval')])}
 <tbody>{rows.map(([k,v])=><tr key={k}><td>{labels[k]}</td><td>{pct(v.up)}</td><td>{pct(v.down)}</td><td>{r.intervals[k]?.map(x=>pct(x,3)).join(' … ')??'—'}</td></tr>)}</tbody></table></div>
 <p className="gold">{tr('สุ่มกลุ่มละ 7 วัน 5,000 ครั้ง ช่วงคร่อมศูนย์ยังสรุปไม่ได้ ข้อมูลนี้เคยใช้แล้วและไม่ได้ปรับผลจากการลองหลายวิธี','5,000 seven-day block resamples. Intervals crossing zero are inconclusive. Reused history, no multiple-testing adjustment.')}</p></section>
 </>}
 </main>
}
