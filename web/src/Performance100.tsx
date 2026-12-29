import {useEffect,useState} from 'react'
import {api} from './api'
import {useLocale} from './locale'
import './performance100.css'

export type Row={
 n:number; qualified:boolean; counts:Record<string,number>
 wins:number; tp:number[]; gross:number; net:number; stress:number; double:number
 minutes:number; dd:number; pf:number|null; ci:number[]|null
 exits:Record<string,number>; markets:Record<string,{n:number;mean:number}>
}
type Report={
 at:number; observing:boolean; active:number; fresh:string[]
 history?:{at:number;rows:Record<string,Row>}|null
 forward:Record<string,Row>
}

export function useLab(){
 const [data,set]=useState<Report>()
 useEffect(()=>{
  const c=new AbortController()
  let timer=0
  async function load(){
   try{
    const next=await api<Report>('/plans100',{signal:c.signal})
    if(!c.signal.aborted)set(next)
   }catch{if(!c.signal.aborted)set(undefined)}
   if(!c.signal.aborted)timer=window.setTimeout(load,15000)
  }
  void load()
  return ()=>{clearTimeout(timer);c.abort()}
 },[])
 return data
}

export function passes(data:Report|undefined,key:string){
 return data?.history?.rows[key]?.qualified===true&&data.forward[key]?.qualified===true
}

function useText(){
 const {language,format,timestamp}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const pct=(x?:number)=>x==null?'—':format(x*100,2)+'%'
 const pf=(r:Row)=>r.pf==null?r.net>0?'∞':'—':format(r.pf,2)
 return {tr,pct,pf,format,timestamp}
}

export function CardResults({data,id}:{data?:Report;id:string}){
 const {tr,pct,pf,format}=useText()
 const rows=[data?.history?.rows[id],data?.forward[id]]
 const verdict=passes(data,id)?tr('ผ่านทั้งสองชุด','Both passed'):
   !rows[0]?.n?tr('ไม่มีผลย้อนหลัง','No replay'):rows[0].n<100?tr('ตัวอย่างย้อนหลังน้อย','Small replay sample'):
   !rows[0].qualified?tr('ย้อนหลังไม่ผ่าน','Replay failed'):
   (rows[1]?.n??0)<50?tr('รอผลสด','Await forward results'):tr('ผลสดไม่ผ่าน','Forward failed')
 return <div className="proof100">
  <strong>100 · {verdict}</strong>
  {rows.map((r,i)=><div key={i} className="line100">
   <span>{i?tr('สด','Forward'):tr('ย้อนหลัง','Replay')} · {r?.n??0}</span>
   {r?.n?<><span>{tr('ชนะ','Win')} {pct(r.wins/r.n)}</span>
    <b className={r.net>0?'positive':'negative'}>{tr('สุทธิ/ครั้ง','Net/trade')} {pct(r.net)}</b></>:<span>—</span>}
  </div>)}
  <details><summary>{tr('ต้นทุน เป้าหมาย และความเสี่ยง','Costs, targets & risk')}</summary>
   {rows.map((r,i)=>r&&<div key={i}>
    <b>{i?tr('สด','Forward'):tr('ย้อนหลัง','Replay')}</b>
    <p>{tr('แผน','Plans')} {r.counts.plans} · {tr('แตะ','Touched')} {r.counts.touched??0} · {tr('หมดอายุ','Expired')} {r.counts.expired??0} · {tr('ซ้อน','Overlap')} {r.counts.overlap??0} · {tr('ขาดช่วง','Gaps')} {r.counts.gap??0} · {tr('เริ่มกลางแท่ง','Late')} {r.counts.late??0}</p>
    {r.n>0&&<>
     <p>TP1 / TP2 / TP3 · {r.tp.map(n=>pct(n/r.n)).join(' / ')}</p>
     <p>{tr('ก่อนหัก / ต้นทุนเฉลี่ย','Gross / avg cost')} · {pct(r.gross)} / {pct(r.gross-r.net)}</p>
     <p>1.5× / 2× · {pct(r.stress)} / {pct(r.double)}</p>
     <p>PF {pf(r)} · DD {pct(r.dd)} · {format(r.minutes,1)} {tr('นาทีเฉลี่ย','min avg')}</p>
     <p>95% CI · {r.ci?pct(r.ci[0])+' … '+pct(r.ci[1]):'—'}</p>
     <p>{tr('ขอบล่างหลังปรับหลายการทดสอบ','Multiplicity-adjusted lower bound')} · {pct(r.ci?.[2])}</p>
     <p>SL {r.exits.sl??0} · Trail {r.exits.trail??0} · TP3 {r.exits.tp3??0} · {tr('ครบเวลา','Timeout')} {r.exits.time??0}</p>
     {Object.entries(r.markets).map(([name,x])=><p key={name}>{name} · n={x.n} · {pct(x.mean)}</p>)}
    </>}
   </div>)}
  </details>
 </div>
}

export function Ranking({data}:{data?:Report}){
 const {tr,pct,pf,timestamp}=useText()
 const [live,toggle]=useState(false),[passed,filter]=useState(false),[search,find]=useState('')
 const rows=live?data?.forward:data?.history?.rows
 const ranked=Object.entries(rows??{}).filter(([k])=>k.toLowerCase().includes(search.toLowerCase())&&(!passed||passes(data,k)))
  .sort(([,a],[,b])=>Number(b.n>=(live?50:100))-Number(a.n>=(live?50:100))||(b.net??-Infinity)-(a.net??-Infinity))
 return <details className="panel panel-pad lab100">
  <summary>Phase 100 · {tr('จัดอันดับแผน','Plan ranking')} · {data?.observing?
   tr('ติดตามสด','Monitoring')+' '+data.fresh.length+'/3 · '+data.active+' '+tr('แผน','plans'):tr('ตัวติดตามไม่พร้อม','Monitor unavailable')}
   {' · '}{tr('ผ่านทั้งสองชุด','Both passed')} {Object.keys(data?.history?.rows??{}).filter(k=>passes(data,k)).length}</summary>
  <div className="desk-row">
   <button aria-pressed={!live} onClick={()=>toggle(false)}>{tr('ย้อนหลัง เม.ย. 2024 – ก.ค. 2025','Replay Apr 2024 – Jul 2025')}</button>
   <button aria-pressed={live} onClick={()=>toggle(true)}>{tr('ผลสด','Forward')}</button>
   <button aria-pressed={passed} onClick={()=>filter(!passed)}>{tr('ผ่านทั้งสองชุดเท่านั้น','Both passed only')}</button>
   <input placeholder={tr('ค้นหาเหรียญ กรอบเวลา หรือแผน','Coin, interval or setup')} value={search} onChange={e=>find(e.target.value)}/>
   {data&&<small>{timestamp(live?data.at:data.history?.at??data.at)}</small>}
  </div>
  <p className="hint">{tr('เรียงตามสุทธิเฉลี่ยต่อครั้ง กลุ่มตัวอย่างน้อยอยู่ท้ายตาราง · SELL วัดผลขายแล้วซื้อกลับเทียบกับถือต่อ · DD จำลองใช้ 10% ต่อครั้ง','Mean net per trade, small samples last · SELL measures selling and replacing vs holding · DD assumes 10% allocation')}</p>
  <p className="hint">{tr('เข้าเมื่อแท่งยืนยัน ไม่ได้กรองคะแนน · ย้อนหลังใช้ข้อมูลที่เคยวิจัยแล้ว สมมติสเปรด 0.02% · ทั้งสองชุดคิดค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อขา','Engulfing confirmation, no score cutoff · Previously studied replay, assumed 0.02% spread · Both charge 0.10% fee and 0.05% slippage per leg')}</p>
  <p className="hint">{tr('เกณฑ์แต่ละชุด · ย้อนหลัง ≥100 / สด ≥50 ครั้ง · PF ≥1.25 · DD ≤15% · สุทธิบวกถึงต้นทุน 2 เท่า · ขอบล่างบวกหลังปรับ 114 กลุ่ม · บวกอย่างน้อย 2 ภาวะที่มีข้อมูลพอ','Gates · ≥100 replay / ≥50 forward · PF ≥1.25 · DD ≤15% · Positive through 2× costs and adjusted lower bound across 114 groups · At least two populated regimes, all positive')}</p>
  {!rows?<p>{tr('ข้อมูลไม่พร้อม','Unavailable')}</p>:!ranked.length?<p>{tr('ไม่มีกลุ่มตรงเงื่อนไข','No matching groups')}</p>:
   <div className="rank100"><table><thead><tr>{[tr('แผน','Setup'),'N',tr('ชนะ','Win'),tr('ก่อนหัก','Gross'),tr('สุทธิ','Net'),'1.5×','2×','PF','DD','95% CI',tr('ผลชุดนี้','Set gate')].map(x=><th key={x}>{x}</th>)}</tr></thead>
   <tbody>{ranked.map(([key,r])=><tr key={key}><td>{key}</td><td>{r.n}</td>
    {r.n?<><td>{pct(r.wins/r.n)}</td><td>{pct(r.gross)}</td><td className={r.net>0?'positive':'negative'}>{pct(r.net)}</td>
    <td>{pct(r.stress)}</td><td>{pct(r.double)}</td><td>{pf(r)}</td><td>{pct(r.dd)}</td>
    <td>{r.ci?pct(r.ci[0])+' … '+pct(r.ci[1]):'—'}</td></>:<td colSpan={8}>—</td>}
    <td>{r.qualified?tr('ผ่าน','Pass'):r.n<(live?50:100)?tr('น้อย','Small'):tr('ไม่ผ่าน','Fail')}</td>
   </tr>)}</tbody></table></div>}
 </details>
}
