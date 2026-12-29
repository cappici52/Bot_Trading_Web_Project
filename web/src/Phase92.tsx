import {useState} from 'react'
import type {Report} from './Planner35'
import {dailyPlan,focusSymbol} from './daily92'
import {useLocale} from './locale'
import {routes} from './navigation36'
import Evidence68 from './Evidence68'

type Props={data?:Report;labels:Record<string,string>;guidance:Record<string,string>;error:boolean}

export default function Phase92({data,labels,guidance,error}:Props){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [pin,select]=useState('')
 const symbol=pin||(data&&focusSymbol(data))||''
 const row=data&&dailyPlan(data,symbol)
 const status=(s?:string)=>s==='preview'?tr('ตัวอย่างเท่านั้น','Preview only'):s?labels[s]:tr('ไม่พร้อมใช้งาน','Unavailable')
 return <main className="workspace hz meta mx-auto">
  <header className="desk-row flex-wrap"><strong>PAPER DESK</strong><span className="tag">92 · {tr('จำลองเท่านั้น','Paper only')}</span>
   <a href={routes[35]}>{tr('กราฟและบันทึก','Chart & journal')} ↗</a>
   <a href={routes[93]}>{tr('ทดสอบจุดเข้าออก','Entry & exit tests')} ↗</a>
   <a href={routes[68]}>{tr('สถิติ','Evidence')} ↗</a>
   <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button>
  </header>
  <div className="my-6"><h1>{tr('แผนวันนี้','Daily plans')}</h1>
   <p className="hint">{tr('อัตโนมัติจะแสดงแผนที่เริ่มติดตามก่อน ตามด้วยแผนรอยืนยัน แล้วจึงดูคะแนน เลือกเหรียญเพื่อคงหน้าจอไว้','Auto prioritizes tracked plans, then pending plans, then scan scores. Select an asset to pin it.')}</p>
  </div>
  <div className="meta-nav flex-wrap mb-4">
   <button aria-pressed={!pin} onClick={()=>select('')}>{tr('อัตโนมัติ','Auto')}</button>
   {data?.symbols.map(s=>{
    const r=dailyPlan(data,s)
    return <button key={s} aria-pressed={s===pin} onClick={()=>select(s)}>{s.replace('USDT','')} · {status(r?.state)} {r&&r.scan.plan.score+'/100'}</button>
   })}
  </div>
  {!row||!data?<section className="panel panel-pad" role="status">{error?tr('เชื่อมต่อไม่ได้ กำลังลองใหม่','Disconnected. Retrying…'):!data?'…':data.paused?tr('พักการติดตามอยู่','Observer paused'):tr('รอก่อน ยังไม่มีข้อมูลสดและแผนที่ไม่หมดอายุ','Wait for a fresh quote and a valid plan.')}</section>:
   <Details data={data} key={symbol} row={row} labels={labels} guidance={guidance} status={status(row.state)}/>}
 </main>
}

export function Details({data,row,labels,guidance,status}:Omit<Props,'data'|'error'>&{data?:Report;row:NonNullable<ReturnType<typeof dailyPlan>>;status:string}){
 const {language,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const {symbol,scan,item,plan:p,entry,stop,investment,stopNet,profits,active}=row
 const live=scan.plan,asset=symbol.replace('USDT','')
 const deadline=active?item?.progress.until:p.expires
 const inside=scan.ask>=p.zone[0]&&scan.ask<=p.entry
 const signed=(v:number)=><span className={v<0?'h-down':'h-up'}>{v>0?'+':''}{f(v)}</span>
 return <>
  <section className="panel panel-pad">
   <div className="flex flex-wrap justify-between gap-3">
    <div><p className="hint">{asset} / USDT · {labels[p.style]} · {p.scale} · {labels[p.state]} {item&&'#'+item.id}</p>
     <h2 className="gold my-2">{status} · {active?tr('ไม่ซื้อเพิ่ม','No additional entry'):tr('ยังไม่ซื้อ · 0 USDT','No entry · 0 USDT')}</h2>
     <p>{tr('สแกนล่าสุด','Latest scan')} {live.score}/100 · {tr('คะแนนเงื่อนไข ไม่ใช่โอกาสชนะ','Rule score only, no win probability')}</p>
    </div>
    <div><p className="hint">Binance Spot · {time(scan.event)}</p><p className="font-mono">Bid {f(scan.bid)} / Ask {f(scan.ask)}</p></div>
   </div>
   <div className="grid gap-3 my-4 sm:grid-cols-2 lg:grid-cols-3">
    <div><p className="hint">{active?tr('ราคาเข้าจำลอง','Simulated fill'):tr('โซนซื้อสมมติ (Ask)','Hypothetical entry (Ask)')}</p>
     <strong className="gold">{active?f(entry):f(p.zone[0])+' – '+f(entry)}</strong></div>
    <div><p className="hint">{active?tr('จำนวนที่ติดตาม','Tracked size'):tr('จำนวนสมมติที่ขอบบน','Size at upper bound')}</p>
     <strong>{f(p.units,8)} {asset} · {f(investment)} USDT</strong></div>
    <div><p className="hint">{active?tr('กำหนดออกตามเวลา','Time exit'):item?tr('หมดเวลารอเข้า','Entry deadline'):tr('ตัวอย่างใช้ถึง','Preview expires')}</p>
     <strong>{deadline?time(deadline):'—'}</strong></div>
   </div>
   <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
    {[stop,...p.targets].map((v,i)=><div key={i} className="rounded-md bg-black/25 p-3">
     <p className="hint">{i?'TP'+i+(i<=(item?.progress.reached??0)?' ✓':''):tr('จุดหยุด SL','Stop SL')}</p>
     <strong className={i?'h-up':'h-down'}>{f(v)}</strong>
     <p>{tr('สุทธิประมาณ','Est. net')} {signed(i?profits[i-1]:stopNet)} USDT</p></div>)}
   </div>
   <p className="hint mt-3">{tr('ทุนอ้างอิง 10,000 USDT · แต่ละช่องสมมติออกทั้งหมดที่ระดับนั้น รวมค่าธรรมเนียม 0.1% และราคาคลาดเคลื่อน 0.05% ต่อขา ผลจริงในการจำลองอาจต่างออกไป','10,000 USDT reference. Each estimate assumes a full exit at that level with 0.1% fee and 0.05% slippage per side. Simulated results may differ.')}</p>
  </section>
  <section className="panel panel-pad mt-4">
   <h2>{active?tr('ติดตามทางออก','Exit rules'):tr('ต้องรออะไร','What needs to happen')}</h2>
   {!active&&<>
    <ul className="list-disc ps-5 my-2">{live.blocks.map(k=><li key={k}>{guidance[k]??labels[k]??k}</li>)}
     {!item&&<li>{tr('ยังไม่มีแผนในคิว ต้องรอระบบบันทึกแผนก่อน','No queued plan. Wait for the observer to register one.')}</li>}
     <li>{inside?tr('Ask อยู่ในโซน','Ask inside zone'):tr('รอ Ask ในโซน','Wait for Ask inside zone')} · {tr('แนวโน้มขึ้น','Bullish')} {['5m','15m'].map(t=>t+(live.tf[t]?' ✓':' ×')).join(' / ')}</li>
     <li>{tr('รอระบบตรวจราคาสด ปริมาณขายที่เพียงพอ และยืนยันหลังเวลาหน่วง','Await server confirmation with a fresh quote and sufficient ask size after latency.')}</li>
    </ul>
   </>}
   <p className="hint">{tr('TP1 เริ่มเลื่อนจุดหยุดตามราคา · TP2 เป็นจุดติดตาม · ออกทั้งหมดเมื่อถึง TP3 จุดหยุด หรือครบเวลา ไม่มีการส่งคำสั่งซื้อขาย','TP1 starts the trailing stop. TP2 marks progress. Full exit at TP3, stop or timeout. No orders are sent.')}</p>
  </section>
  {data&&<Evidence68 data={data} symbol={symbol} labels={labels} match={p}/>}
 </>
}
