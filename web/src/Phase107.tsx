import {useEffect,useState} from 'react'
import {useLocale} from './locale'

type Portfolio={risk:number;guarded:boolean;scale:number;final:number;profit:number;drawdown:number;peakRisk:number;minCash:number;maxOpen:number;counts:Record<string,number>}
type Report={plan:{version:number;capital:number;risks:number[];correlation:number;cluster:number;total:number};n:number;rows:Portfolio[];cut:number;pairs:{a:string;b:string;r:number}[]}

export function Phase107({symbol}:{symbol:string}){
 const {language,format,timestamp}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const pct=(v:number)=>format(v*100,2)+'%'
 const [data,set]=useState<Report>()
 const [failed,fail]=useState(false)
 const [scale,cost]=useState(1)
 const [count,losses]=useState(14)
 const [selected,filter]=useState(true)
 useEffect(()=>{
  const controller=new AbortController()
  fetch('/study107.json',{cache:'no-store',signal:controller.signal}).then(async r=>{
   if(!r.ok)throw Error()
   const x:Report=await r.json()
   if(x.plan?.version!==1||x.rows?.length!==12||!x.pairs)throw Error()
   if(!controller.signal.aborted)set(x)
  }).catch(()=>{if(!controller.signal.aborted)fail(true)})
  return ()=>controller.abort()
 },[])
 const pairs=data?.pairs.filter(p=>!selected||p.a===symbol||p.b===symbol)??[]
 return <details className="panel panel-pad lab100">
  <summary>107 · {tr('ความเสี่ยงพอร์ตจำลอง','Paper portfolio risk')} · Retest + BTC · {data?format(data.plan.capital,0)+' USDT':failed?tr('รายงานไม่พร้อม','Unavailable'):'…'}</summary>
  {data&&<>
   <p className="hint">{tr('ย้อนหลัง 2023 – ก.ค. 2025 · โอกาสเดิม','Replay 2023 – Jul 2025 · Original opportunities')} {data.n} · {tr('เงินสดเท่านั้น · จำกัดต่อเหรียญ 25% เมื่อเข้า · ไม่เปลี่ยนพอร์ตสด','Cash only · 25% per coin at entry · No live portfolio changes')}</p>
   <div className="desk-row"><b>{tr('ต้นทุน','Costs')}</b>{[1,2].map(v=><button key={v} aria-pressed={v===scale} onClick={()=>cost(v)}>{v}×</button>)}
    <span>{tr('แบบจำกัด · รวม','Guarded · Total')} {pct(data.plan.total)} · {tr('กลุ่มสัมพันธ์','Linked group')} {pct(data.plan.cluster)}</span></div>
   <div className="rank100"><table><thead><tr>{[tr('เสี่ยง/ครั้ง','Risk/trade'),tr('เพดานรวม','Guard'),tr('เทรด','Trades'),tr('ชนะ','Win rate'),tr('เงินปลายงวด','Final USDT'),tr('กำไรสุทธิ','Net USDT'),tr('ผลตอบแทน','Return'),tr('ขาดทุนสูงสุด','Max drawdown'),tr('ถือพร้อมกันสูงสุด','Peak positions'),tr('เงินสดต่ำสุด','Min cash'),tr('ข้าม','Skipped')].map(k=><th key={k}>{k}</th>)}</tr></thead>
    <tbody>{data.rows.filter(r=>r.scale===scale).map(r=><tr key={String(r.risk)+r.guarded}>
     <td>{pct(r.risk)}</td><td>{r.guarded?tr('จำกัด','On'):tr('ปิด','Off')}</td><td>{r.counts.taken}</td>
     <td>{pct(r.counts.wins/r.counts.taken)}</td><td>{format(r.final,2)}</td><td className={r.profit>=0?'positive':'negative'}>{format(r.profit,2)}</td>
     <td>{pct(r.profit/data.plan.capital)}</td><td className="negative">{pct(r.drawdown)}</td><td>{r.maxOpen}</td><td>{format(r.minCash,2)}</td><td>{data.n-r.counts.taken}</td>
    </tr>)}</tbody></table></div>
   <p className="hint">{tr('ขนาดสถานะขึ้นกับระยะถึง SL และต้นทุน วัดผลขาดทุนจากจุดสูงสุดด้วยราคาปิดรายนาที ค่าใช้จ่ายเปลี่ยนได้ทั้งขนาดและจำนวนเทรด','Size uses stop distance and costs. Drawdown uses minute closes. Costs affect both size and trade count.')}</p>
   <h3>{tr('หากขาดทุนเต็มวงเงินทุกครั้ง','Full risk lost on each trade')}</h3>
   <div className="desk-row"><label>{tr('แพ้ติดกัน','Consecutive losses')} {count} <input type="range" min={10} max={30} value={count} onChange={e=>losses(Number(e.target.value))}/></label>
    {data.plan.risks.map(r=><span key={r}>{pct(r)} → <b className="negative">−{pct(1-(1-r)**count)}</b> · {format(data.plan.capital*(1-r)**count,2)} USDT</span>)}</div>
   <p className="hint">{tr('คำนวณแยกทีละครั้งจากทุนคงเหลือ ไม่รวมการกระโดดข้าม SL','Sequential compounding on remaining equity. Gaps beyond the stop are excluded.')}</p>
   <details><summary>{tr('ความสัมพันธ์ 60 วัน ณ โอกาสสุดท้าย','60-day correlations at the final opportunity')} · {timestamp(data.cut)}</summary>
    <div className="desk-row"><button aria-pressed={selected} onClick={()=>filter(true)}>{symbol}</button><button aria-pressed={!selected} onClick={()=>filter(false)}>{tr('ทุกคู่','All pairs')}</button>
     <span>{tr('จัดกลุ่มเมื่อค่าสหสัมพันธ์ตั้งแต่','Linked at or above')} {data.plan.correlation}</span></div>
    <div className="rank100" style={{maxHeight:280,overflow:'auto'}}><table><thead><tr><th>A</th><th>B</th><th>Pearson r</th></tr></thead><tbody>
     {pairs.map(p=><tr key={p.a+p.b}><td>{p.a}</td><td>{p.b}</td><td className={p.r>=data.plan.correlation?'gold':''}>{format(p.r,3)}</td></tr>)}
    </tbody></table></div>
   </details>
  </>}
 </details>
}
