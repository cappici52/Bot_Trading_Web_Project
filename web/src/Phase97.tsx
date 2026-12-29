import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Score={net:number;dd:number;buys:number;cost:number;final:number}
type Results={scores:Record<string,Score>;markets:Record<string,{days:number;pnl:Record<string,number>}>}
type Panel={start:number;end:number;normal:Results;stress:Results}
type Report={at:number;panels:Record<string,Panel>;ci:{normal:number[];stress:number[]}}
const methods=['75-full','router','btc']
const quarter=(t:number)=>new Date(t).getUTCFullYear()+' Q'+(1+Math.floor(new Date(t).getUTCMonth()/3))

export default function Phase97(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>(),[index,select]=useState(-1),[stress,toggle]=useState(false)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study97.json',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(set).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const header=<header className="desk-row flex-wrap"><strong>PAPER DESK</strong><span className="tag">97 · {tr('ย้อนหลัง','Historical')}</span>
  <a href={routes[98]}>{tr('แข่ง 4 พอร์ต','Paper competition')} ↗</a>
  <a href={routes[96]}>{tr('สลับตามตลาด','Regime routing')} ↗</a>
  <a href={routes[95]}>{tr('เทียบกลยุทธ์','Compare strategies')} ↗</a>
  <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 if(!data)return <main className="workspace hz meta mx-auto">{header}<p>{data===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p></main>
 const panels=Object.values(data.panels).sort((a,b)=>a.start-b.start)
 const mode=stress?'stress':'normal',ci=data.ci[mode]
 const pct=(v:number)=>f(v*100,2)+'%'
 const signed=(v:number,percent=false)=><span className={v>0?'h-up':v<0?'h-down':''}>{v>0?'+':''}{percent?pct(v):f(v,2)}</span>
 const head=(cells:string[])=><thead><tr>{cells.map(h=><th key={h}>{h}</th>)}</tr></thead>
 const labels:Record<string,string>={'75-full':tr('75 · ครบทุกกรอบ','75 · All frames'),router:tr('96 · สลับตามตลาด','96 · Regime routing'),btc:tr('ถือ BTC','BTC hold'),
  bear:tr('ขาลง ≤ −10%','Bear ≤ −10%'),sideways:tr('ในกรอบ ±10% ไม่รวมขอบ','Within ±10% exclusive'),bull:tr('ขาขึ้น ≥ 10%','Bull ≥ 10%')}
 const selected=index<0?panels:[panels[index]]
 const wins=panels.filter(p=>p[mode].scores.router.net>p[mode].scores['75-full'].net).length
 return <main className="workspace hz meta mx-auto">
  {header}
  <div className="workspace-header flex-wrap gap-3">
   <div><h1>{tr('ทดสอบซ้ำในตลาดต่างช่วง','Earlier market tests')}</h1>
    <p className="hint">{time(data.at)} · {tr('ทุนจำลองเริ่มใหม่ทุกไตรมาส 10,000 USDT','10,000 USDT reset each quarter')} · UTC</p></div>
   <div className="meta-nav">{[false,true].map(v=><button key={String(v)} aria-pressed={stress===v} onClick={()=>toggle(v)}>{v?tr('ต้นทุน ×2','2× costs'):tr('ต้นทุนปกติ','Normal costs')}</button>)}</div>
  </div>
  <div className="grid gap-3 sm:grid-cols-3 my-4">
   {methods.map(k=>{
    const scores=panels.map(p=>p[mode].scores[k])
    return <section key={k} className="panel panel-pad">
     <h2>{labels[k]}</h2><div className="text-2xl my-2">{scores.filter(x=>x.net>0).length} / {panels.length} <span className="hint">{tr('ไตรมาสที่กำไร','positive quarters')}</span></div>
     <p>{tr('แย่สุด','Worst')} {signed(Math.min(...scores.map(x=>x.net)),true)} · {tr('ซื้อ','Buys')} {scores.reduce((n,x)=>n+x.buys,0)}</p>
     <p className="hint">{tr('ลดลงจากจุดสูงสุดมากที่สุด','Largest drawdown')} {pct(Math.max(...scores.map(x=>x.dd)))}</p>
    </section>
   })}
  </div>
  <section className="panel panel-pad">
   <h2>{tr('Phase 96 ชนะ Phase 75','Phase 96 beat Phase 75')} · {wins} / {panels.length}</h2>
   <p className="hint">{tr('ผลสุทธิหลังหักค่าธรรมเนียมและราคาคลาดเคลื่อนต่อขา','Net returns after fees and slippage per side')} {stress?'0.20% + 0.10%':'0.10% + 0.05%'} · {tr('DD วัดจากยอดสิ้นวัน','Daily close DD')}</p>
   <div className="table-scroll"><table>
    {head([tr('ไตรมาส','Quarter'),'P75','P96',tr('ถือ BTC','BTC hold'),'P75 DD','P96 DD','BTC DD'])}
    <tbody>{panels.map((p,i)=><tr key={p.start} className={index===i?'bg-teal-400/10':''}>
     <td><button className="underline" aria-pressed={index===i} onClick={()=>select(i)}>{quarter(p.start)}</button></td>
     {methods.map(k=><td key={k}>{signed(p[mode].scores[k].net,true)}</td>)}
     {methods.map(k=><td key={k}>{pct(p[mode].scores[k].dd)}</td>)}
    </tr>)}</tbody>
   </table></div>
   <p className="hint mt-3">{tr('ช่วงความเชื่อมั่น 95% ของส่วนต่างผลตอบแทนลอการิทึมรายวัน P96 ลบ P75','95% interval for mean daily log return difference, P96 minus P75')} · {f(ci[0],2)} {tr('ถึง','to')} {f(ci[1],2)} bp</p>
   <p className="gold">{ci[0]<=0&&ci[1]>=0&&tr('ช่วงคร่อมศูนย์ ยังยืนยันไม่ได้ว่าวิธีไหนดีกว่า · ','The interval spans zero, so superiority is unproven. ')}{tr('ข้อมูลบางส่วนเคยใช้วิจัย ยังไม่ใช่ชุดทดสอบใหม่ที่กันไว้','Prior research overlaps these dates. No fresh holdout claim.')}</p>
  </section>
  <section className="panel panel-pad mt-4">
   <h2>{tr('กำไรขาดทุนรายวันตามแนวโน้ม BTC','Daily P&L by BTC trend')} · USDT</h2>
   <div className="meta-nav flex-wrap my-3"><button aria-pressed={index===-1} onClick={()=>select(-1)}>{tr('รวมทุกช่วง','All periods')}</button>
    {panels.map((p,i)=><button key={p.start} aria-pressed={index===i} onClick={()=>select(i)}>{quarter(p.start)}</button>)}</div>
   <div className="table-scroll"><table>
    {head([tr('ย้อนหลัง 30 วัน','Prior 30 days'),tr('จำนวนวัน','Days'),'P75','P96',tr('ถือ BTC','BTC hold')])}
    <tbody>{['bear','sideways','bull'].map(label=>{
     const rows=selected.map(p=>p[mode].markets[label]),days=rows.reduce((n,x)=>n+x.days,0)
     return <tr key={label}><td>{labels[label]}</td><td>{days}</td>
      {methods.map(k=><td key={k}>{days?signed(rows.reduce((n,x)=>n+x.pnl[k],0)):'—'}</td>)}</tr>
    })}</tbody>
   </table></div>
   <p className="hint mt-3">{tr('จัดกลุ่มจากราคา BTC ที่ปิดถึงเมื่อวาน รวมการเปลี่ยนมูลค่าของสถานะที่ถือข้ามวัน ตารางนี้ใช้วิเคราะห์ผลเท่านั้น กฎเข้าเดิมของ Phase 96 ยังดู 24 ชั่วโมง ผลรวมข้ามไตรมาสไม่ได้ทบต้น','Based on BTC closes through yesterday. Includes positions held overnight. These groups are descriptive. Phase 96 still uses 24 hours for entry. Sums do not compound across quarters.')}</p>
   {index>=0&&<div className="table-scroll"><table>
    {head([quarter(panels[index].start),tr('ซื้อ','Buys'),tr('ต้นทุน USDT','Costs USDT'),tr('ปลายงวด USDT','Ending USDT')])}
    <tbody>{methods.map(k=>{const v=panels[index][mode].scores[k];return <tr key={k}><td>{labels[k]}</td><td>{v.buys}</td><td>{f(v.cost)}</td><td>{f(v.final)}</td></tr>})}</tbody>
   </table></div>}
  </section>
  <p className="hint my-4">{tr('เลือกเฉพาะไตรมาสก่อน เม.ย. 2024 ที่ข้อมูลนาที BTC, ETH, SOL ครบรวม 80 วันก่อนเริ่ม ข้ามช่วงขาดข้อมูล ไม่เติมราคา ปิดพอร์ตทุกสิ้นไตรมาส ยังไม่เปลี่ยนกฎแผนสด','Only complete BTC, ETH and SOL minute quarters before April 2024 including 80 warm-up days. Incomplete periods skipped. All positions close at quarter end. Daily plans unchanged.')}</p>
 </main>
}
