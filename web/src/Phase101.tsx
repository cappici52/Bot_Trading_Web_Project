import {useEffect,useState} from 'react'
import {api} from './api'
import {useLocale} from './locale'
import type {Row} from './Performance100'

type Cut={n:number;mean:number|null}
type Extended=Row & {stable:boolean;years:Record<string,Cut>;earlier:Cut;recent:Cut}
type Report={phase106?:import('./Phase106').Audit106;phase105?:import('./Phase105').Audit105;phase104?:import('./Phase104').Audit104;phase103?:import('./Phase103').Audit;fresh:string[];observing:boolean;active:number;forward:Record<string,Row>
 history?:{symbols:Record<string,{diagnostic?:Diagnostic;days:number;rows:Record<string,Extended>}>}|null}

export function use101(){
 const [data,set]=useState<Report>()
 useEffect(()=>{
  const c=new AbortController()
  let timer=0
  async function read(){
   try{
    const x=await api<Report>('/plans102',{signal:c.signal})
    if(!c.signal.aborted)set(x)
   }catch{if(!c.signal.aborted)set(undefined)}
   if(!c.signal.aborted)timer=window.setTimeout(read,15000)
  }
  void read()
  return ()=>{c.abort();clearTimeout(timer)}
 },[])
 return data
}

function useText(){
 const {language,format}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const pct=(x?:number|null)=>x==null?'—':format(x*100,3)+'%'
 const cut=(x:Cut)=>pct(x.mean)+' ('+x.n+')'
 return {tr,pct,cut}
}

export function Table101({data,symbol}:{data?:Report;symbol:string}){
 const {tr,pct,cut}=useText()
 const [kind,pick]=useState('1d/BREAKOUT')
 const rows=Object.entries(data?.history?.symbols??{}).map(([coin,x])=>({coin,row:x.rows[kind],days:x.days}))
   .filter(x=>x.row?.n).sort((a,b)=>b.row.net-a.row.net)
 return <details className="panel panel-pad lab100">
  <summary>Phase 102 · Daily Breakout & Swing · {tr('เปรียบเทียบ 20 เหรียญ','Compare 20 coins')} · {tr('ฟีดใหม่','New feeds')} {data?.fresh.length??0}/17 · {data?.observing?tr('ติดตาม ','Tracking ')+data.active:tr('พักการติดตาม','Observer offline')}</summary>
  <BnbBreakdown d={data?.history?.symbols.BNBUSDT?.diagnostic}/>
  <div className="desk-row">
   {['1d/BREAKOUT','1h/SWING','4h/SWING','1d/SWING'].map(k=><button key={k} aria-pressed={kind===k} onClick={()=>pick(k)}>{k}</button>)}
   <span>{tr('ผ่าน','Passed')} {rows.filter(x=>x.row.stable).length}/{rows.length}</span>
  </div>
  <p className="hint">{tr('ม.ค. 2022 – ก.ค. 2025 · สุทธิเฉลี่ยต่อครั้ง (จำนวนครั้ง) · แบ่งช่วงที่ 1 เม.ย. 2024 · ข้อมูลทับซ้อน Phase 100 ห้ามรวมยอด','Jan 2022 – Jul 2025 · Mean net per trade (count) · Split 1 Apr 2024 · Overlaps Phase 100, do not combine counts')}</p>
  {rows.length?<div className="rank100"><table><thead><tr>{[tr('เหรียญ','Coin'),'N',tr('ชนะ','Wins'),tr('สุทธิ','Net'),'2×',tr('ช่วงแรก','Earlier'),tr('ช่วงหลัง','Recent'),'2022','2023','2024','2025','95% CI'].map(x=><th key={x}>{x}</th>)}</tr></thead>
   <tbody>{rows.map(({coin,row:r,days})=><tr key={coin}><td className={coin===symbol?'gold':''}>{coin} <small>· {days} {tr('วัน','days')}</small></td>
    <td>{r.n}</td><td>{pct(r.wins/r.n)}</td><td className={r.net>0?'positive':'negative'}>{pct(r.net)}</td><td>{pct(r.double)}</td>
    <td>{cut(r.earlier)}</td><td>{cut(r.recent)}</td>{Object.entries(r.years).map(([y,x])=><td key={y}>{cut(x)}</td>)}
    <td>{r.ci?pct(r.ci[0])+' … '+pct(r.ci[1]):'—'}</td></tr>)}</tbody></table></div>:<p>{tr('ผลย้อนหลังยังไม่พร้อม','Replay unavailable')}</p>}
  <p className="hint">{tr('ใช้ต้นทุนและวิธียืนยันของ Phase 100 · ต้องผ่านเกณฑ์ย้อนหลังและบวกทุกปีที่ทดสอบ ปีละอย่างน้อย 10 ครั้ง · ปี 2025 มีถึงเดือนกรกฎาคม','Phase 100 costs and confirmation · Requires replay gates and positive results each year with ≥10 closes per year · 2025 ends in July')}</p>
 </details>
}

export function Result101({data,symbol,id,extra}:{data?:Report;symbol:string;id:string;extra:boolean}){
 const {tr,pct,cut}=useText()
 const r=data?.history?.symbols[symbol]?.rows[id]
 const live=data?.forward[symbol+'/'+id]
 if(!extra&&!r)return null
 return <div className="proof100">
  <strong>102 · {r?.n?(r.stable?tr('ผ่านย้อนหลัง','Replay passed'):tr('ย้อนหลังไม่ผ่าน','Replay failed')):tr('ไม่มีผลย้อนหลังชุดนี้','No matching replay')}</strong>
  {r?.n?<><div className="line100"><span>2022–25 · {r.n}</span><span>{tr('ชนะ','Win')} {pct(r.wins/r.n)}</span><span>{tr('สุทธิ/ครั้ง','Mean net')} {pct(r.net)}</span></div>
   <p className="hint">{tr('ช่วงแรก → ช่วงหลัง','Earlier → recent')} · {cut(r.earlier)} → {cut(r.recent)}</p>
   <details><summary>{tr('ความเสี่ยงและต้นทุน 102','Risk and costs 102')}</summary>
    <p>{tr('ก่อนหัก / สุทธิ / ต้นทุนสองเท่า','Gross / net / double costs')} · {pct(r.gross)} / {pct(r.net)} / {pct(r.double)}</p>
    <p>PF {r.pf?.toFixed(2)??'—'} · DD {pct(r.dd)} · 95% CI {r.ci?pct(r.ci[0])+' … '+pct(r.ci[1]):'—'}</p>
    <p>TP1 / TP2 / TP3 · {r.tp.map(n=>pct(n/r.n)).join(' / ')}</p>
    <p>{tr('เกณฑ์ขั้นต่ำ 100 ครั้งและบวกทุกปี · ข้อมูลทับซ้อน Phase 100','Minimum 100 closes and positive every year · Overlaps Phase 100')}</p>
   </details></>:null}
  {extra&&<div className="line100"><span>{tr('สด','Forward')} · {live?.n??0}</span>
   {live?.n?<><span>{tr('ชนะ','Win')} {pct(live.wins/live.n)}</span><span>{tr('สุทธิ','Net')} {pct(live.net)}</span></>:tr('ยังไม่มีผลปิดครบ','No complete observations')}</div>}
 </div>
}

type Period={n:number;wins:number;net:number;gross:number;cost:number;winner:number|null;loser:number|null;tp:number[]}
type Effect={name:string;earlier:Cut;recent:Cut;delta:number}
type Diagnostic={earlier:Period;recent:Period;ci:number[];crossing:number;exits:Effect[];regimes:Effect[]}

function BnbBreakdown({d}:{d?:Diagnostic}){
 const {tr,pct,cut}=useText()
 if(!d)return null
 const points=(x:number)=>(x*100).toFixed(3)+' '+tr('จุดเปอร์เซ็นต์','pp')
 const labels:Record<string,string>={time:tr('ครบเวลา','Time exit'),sl:'SL',trail:tr('เลื่อนจุดหยุด','Trailing stop'),tp3:'TP3'}
 return <details className="bnb102">
  <summary>BNB · 1d/BREAKOUT · {tr('ทำไมผลสุทธิต่อครั้งเปลี่ยน','Change in mean net return')} {pct(d.earlier.net)} → {pct(d.recent.net)}</summary>
  <p>{tr('ช่วงหลังชนะน้อยลงและกำไรเฉลี่ยเมื่อชนะต่ำลง แม้ต้นทุนใกล้เดิม ผลเฉลี่ยก่อนหักต้นทุนก็ติดลบแล้ว','Fewer wins and smaller average gains. Gross returns turned negative while costs stayed similar.')}</p>
  <div className="rank100"><table><thead><tr>{[tr('ช่วง','Period'),tr('ชนะ','Wins'),tr('ก่อนหัก','Gross'),tr('ต้นทุน','Costs'),tr('สุทธิ','Net'),tr('เฉลี่ยเมื่อชนะ','Mean win'),tr('เฉลี่ยเมื่อแพ้','Mean loss'),'TP1 / TP2 / TP3'].map(x=><th key={x}>{x}</th>)}</tr></thead>
  <tbody>{[d.earlier,d.recent].map((x,i)=><tr key={i}><td>{i?'04/2024 – 07/2025':'01/2022 – 03/2024'}</td>
   <td>{x.wins}/{x.n} · {pct(x.wins/x.n)}</td><td>{pct(x.gross)}</td><td>{pct(x.cost)}</td><td>{pct(x.net)}</td>
   <td>{pct(x.winner)}</td><td>{pct(x.loser)}</td><td>{x.tp.join(' / ')}</td></tr>)}</tbody></table></div>
  <div className="rank100"><table><thead><tr><th>{tr('เหตุผลออก / ภาวะ BTC','Exit / BTC regime')}</th><th>{tr('ช่วงแรก','Earlier')}</th><th>{tr('ช่วงหลัง','Recent')}</th><th>{tr('ส่วนที่ทำให้ค่าเฉลี่ยเปลี่ยน','Contribution to change')}</th></tr></thead>
  <tbody>{[...d.exits,...d.regimes].map(x=><tr key={x.name}><td>{labels[x.name]??'BTC · '+x.name}</td><td>{cut(x.earlier)}</td><td>{cut(x.recent)}</td><td>{points(x.delta)}</td></tr>)}</tbody></table></div>
  <p className="hint">{tr('แยกเทรดชุดเดียวกันสองมุม ห้ามบวกข้ามกลุ่ม · ตัดรายการข้ามช่วง','Two views of the same trades. Do not add across views · Excluded crossing trades')} {d.crossing} · 95% CI Δ {d.ci.map(points).join(' … ')} · {tr('ช่วงคร่อมศูนย์ ยังสรุปไม่ได้ว่าผลแย่ลงถาวร','Includes zero. A lasting decline is unproven.')}</p>
 </details>
}
