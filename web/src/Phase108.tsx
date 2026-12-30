import {useEffect,useState} from 'react'
import './performance100.css'
import './phase108.css'
import {useLocale} from './locale'

type Result={n:number;wins:number;net:number;dd:number;annual:Record<string,number>;score:number|null}
type Model=Result & {kind:string;stress:Result[];regimes:Record<string,Result>}
type Coverage=Record<string,{start:number;end:number;minutes:number}>
type Study={bridge?:Pick<Result,"n"|"net"|"dd">[];at:number;winner:string;methods:Model[];ranking:Model[];first:number;coverage:Coverage;
 plan:{version:number;scales:number[];minimum:number;draws:number}
 walk:{folds:(Result&{year:number;train:number;kind:string|null})[];linked:number;
 mc:{quantiles:number[];losing:number;dd95:number}}
 final:{results:Result[];assets:string[];coverage:Coverage}}

export default function Offline108(){
 const {language,setLanguage}=useLocale()
 return <main className="offline108">
  <header className="desk-row"><div><small>PAPER DESK · 108</small>
   <h1>{language==='th'?'ผลทดสอบย้อนหลัง':'Historical backtest'}</h1></div>
   <button onClick={()=>setLanguage(language==='th'?'en':'th')}>{language==='th'?'English':'ไทย'}</button></header>
  <p><a className="sky" href={'/?study=109&lang='+language}>{language==='th'?'109 · คัดเหรียญย้อนหลัง':'109 · Historical coin selection'} →</a></p>
  <Phase108 standalone/>
 </main>
}

export function Phase108({standalone=false}:{standalone?:boolean}){
 const {language,format}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [study,set]=useState<Study>()
 const [failed,fail]=useState(false)
 const [tab,select]=useState('walk')
 const [cost,pick]=useState(0)
 const pct=(n:number)=>format(n*100,2)+'%'
 const date=(n:number)=>new Date(n).toISOString().slice(0,10)
 const variant=(k:string|null)=>k==='btc'?'Retest + BTC':k==='break'?'Breakout':k==='retest'?'Retest':tr('เงินสด','Cash')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study108.json',{cache:'no-store',signal:c.signal}).then(async r=>{
   if(!r.ok)throw Error()
   const x:Study=await r.json()
   if(x.plan?.version!==1||x.final?.results?.length!==4||!x.walk?.mc)throw Error()
   if(!c.signal.aborted)set(x)
  }).catch(()=>{if(!c.signal.aborted)fail(true)})
  return ()=>c.abort()
 },[])
 const regimes:Record<string,string>={range:tr('ออกข้าง','Sideways'),up:tr('ขึ้น','Up'),strong:tr('ขึ้นแรง','Strong up'),down:tr('ลง','Down'),volatile:tr('ผันผวนสูง','Volatile')}
 const net=(r:Result)=><span className={r.net>0?'positive':r.net<0?'negative':''}>{r.n?pct(r.net):'—'}</span>
 function table(entries:[string,Result][],rank=false){
  return <div className="rank100"><table><thead><tr>
   <th>{tr('ช่วง / วิธี','Period / strategy')}</th><th>N</th><th>{tr('ชนะ','Win rate')}</th><th>{tr('สุทธิ','Return')}</th><th>{tr('ขาดทุนสูงสุด','Max drawdown')}</th>
   {rank&&<><th>{tr('ปีบวก','Positive years')}</th><th>{tr('คะแนน','Score')}</th></>}
  </tr></thead><tbody>{entries.map(([label,r])=><tr key={label}>
   <td>{label}</td><td>{r.n}</td><td>{r.n?pct(r.wins/r.n):'—'}</td><td>{net(r)}</td><td>{r.n?pct(r.dd):'—'}</td>
   {rank&&<><td>{Object.values(r.annual).filter(n=>n>0).length}/{Object.keys(r.annual).length}</td><td>{r.score==null?'—':format(r.score,3)}</td></>}
  </tr>)}</tbody></table></div>
 }
 const mc=study?.walk.mc
 return <details open={standalone||undefined} className="panel panel-pad lab100">
  <summary>108 · {tr('ทดสอบย้อนหลัง 50 เหรียญ','50-coin backtest')} · Walk-forward & Monte Carlo</summary>
  {!standalone&&<a className="sky" href={'/?study=108&lang='+language}>{tr('เปิดเฉพาะรายงานย้อนหลัง','Open standalone report')} ↗</a>}
  {study&&mc?<><p className="hint">{tr('คลังตั้งแต่ 2018 · รายการแรกหลังสะสมข้อมูล','Archives from 2018 · First eligible observation')} {date(study.first)} – 2025-07-31 · 10,000 USDT · {tr('เสี่ยง 1% ต่อครั้ง จำกัดรวม 3% กลุ่มสัมพันธ์ 1.5%','1% risk, 3% total, 1.5% linked')}</p>
   <div className="desk-row">{Object.entries({walk:'Walk-forward',final:tr('ทดสอบแยก 10 เหรียญ','10 held-out coins'),rank:tr('อันดับและต้นทุน','Ranking and costs'),regime:tr('ภาวะ BTC','BTC regimes'),coverage:tr('คลังข้อมูล','Coverage')}).map(([k,v])=>
    <button key={k} aria-pressed={tab===k} onClick={()=>select(k)}>{v}</button>)}</div>
   {tab==='walk'&&<>
    <h3>{tr('ผลตอบแทนเชื่อมแต่ละรอบ','Linked test return')} · {pct(study.walk.linked)}</h3>
    <p className="hint">{tr('เลือกจากปีก่อนหน้า ทดสอบปีถัดไป เว้น 72 ชั่วโมงท้ายรอบ ปี 2025 สิ้นสุด ก.ค.','Choose on prior years, test next year. Last 72 hours excluded for entries. 2025 ends in July.')}</p>
    <div className="fold108">{study.walk.folds.map(r=><div key={r.year}>
      <b>{r.year}</b><div><i style={{width:Math.abs(r.net)*50/Math.max(.01,...study.walk.folds.map(x=>Math.abs(x.net)))+'%',
        ...(r.net<0?{right:'50%',background:'#fb7185'}:{left:'50%',background:'#41d7b1'})}}/></div><span>{pct(r.net)}</span>
    </div>)}</div>
    {table(study.walk.folds.map(r=>[r.year+' · '+variant(r.kind),r]))}
    <h3>Monte Carlo · {format(study.plan.draws,0)}</h3>
    <p>{tr('ผลตอบแทน P5 / กลาง / P95','Return P5 / median / P95')}　{mc.quantiles.map(pct).join(' / ')}</p>
    <p>{tr('รอบที่ขาดทุน','Loss frequency')} {pct(mc.losing)} · {tr('ขาดทุนสูงสุดรายวัน P95','Daily drawdown P95')} {pct(mc.dd95)}</p>
    {study.bridge&&<details><summary>{tr('เทียบผลเดิม Phase 107 กับการขยายกลุ่ม','Phase 107 and the expanded sample')}</summary>
     <p className="hint">{tr('Retest + BTC แบบคงที่ · ย้อนประวัติไกลขึ้นทำให้บางเหรียญพร้อมเข้าเร็วขึ้น ทุกแถวจำลองเงินทุนแยกกัน','Fixed Retest + BTC. More warm-up changes eligibility. Each row has its own capital.')}</p>
     <div className="rank100"><table><thead><tr><th>{tr('กลุ่ม','Sample')}</th><th>N</th><th>{tr('สุทธิ','Return')}</th><th>{tr('ขาดทุนสูงสุด','Max drawdown')}</th></tr></thead>
      <tbody>{study.bridge.map((r,i)=><tr key={i}><td>{[tr('20 เดิม · Phase 107','Original 20 · Phase 107'),tr('20 เดิม · เริ่มวันเดียวกัน ประวัติยาวขึ้น','Original 20 · Same start, more history'),tr('20 เดิม · เต็มช่วง','Original 20 · Full history'),tr('20 เพิ่ม · เต็มช่วง','Additional 20 · Full history'),tr('40 รวม · เต็มช่วง','Combined 40 · Full history')][i]}</td>
      <td>{r.n}</td><td>{pct(r.net)}</td><td>{pct(r.dd)}</td></tr>)}</tbody></table></div>
    </details>}
    <p className="hint">{tr('สุ่มซ้ำผลตอบแทนพอร์ตเดิมเป็นช่วง 7 วัน ใช้วัดความไวต่อการเรียงลำดับ ไม่ใช่โอกาสขาดทุนในอนาคต','Resampled seven-day return blocks. Sensitivity to sequence, not a forecast.')}</p>
   </>}
   {tab==='final'&&<>
    <h3>{variant(study.winner)} · 2024-08 – 2025-07</h3>
    <p>{tr('เลือกครั้งเดียวจาก 40 เหรียญถึง ก.ค. 2024 · มีโอกาสเข้าในชุดแยก','Locked on 40 coins through July 2024 · Held-out coins with setups')} {study.final.assets.length}/10</p>
    <p className="hint">{Object.keys(study.final.coverage).map(x=>x.replace('USDT','')).join(' · ')}</p>
    {table(study.final.results.map((r,i)=>[tr('ต้นทุน ','Costs ')+study.plan.scales[i]+'×',r]))}
    <p className="hint">{tr('แยกเหรียญจากชุดพัฒนา แต่ยังอยู่ในตลาดเดียวกัน ใช้ BTC เป็นข้อมูลประกอบ','Separate coins share market exposure and BTC context.')}</p>
    <details><summary>{tr('อันดับตอนล็อกกฎ','Ranking at selection')}</summary>{table(study.ranking.map(m=>[variant(m.kind),m]),true)}</details>
   </>}
   {tab==='rank'&&<>
    <p>{tr('สำรวจ 40 เหรียญถึง ก.ค. 2025 · อันดับใช้ต้นทุนปกติ','Descriptive 40-coin comparison through July 2025 · Base-cost ranking')}</p>
    {table(study.methods.map(m=>[variant(m.kind),m]),true)}
    <p className="hint">{tr('คะแนน = ผลตอบแทน − ขาดทุนสูงสุด − 0.1 × สัดส่วนปีที่ขาดทุน · ขั้นต่ำ 30 ครั้ง','Score = return − maximum drawdown − 0.1 × share of losing years · Minimum 30 trades')}</p>
    <div className="desk-row">{study.plan.scales.map((s,i)=><button key={s} aria-pressed={cost===i} onClick={()=>pick(i)}>{tr('ต้นทุน','Cost')} {s}×</button>)}</div>
    {table(study.methods.map(m=>[variant(m.kind),m.stress[cost]]))}
   </>}
   {tab==='regime'&&<>
    <p className="hint">{tr('จำลองพอร์ตแยกตามภาวะ BTC ตอนตั้งแผน ห้ามรวมผลตอบแทนข้ามกลุ่ม','Separate portfolios by BTC regime at setup. Returns are not additive.')}</p>
    {study.methods.map(m=><section key={m.kind}><h3>{variant(m.kind)}</h3>{table(Object.entries(m.regimes).map(([k,r])=>[regimes[k],r]))}</section>)}
   </>}
   {tab==='coverage'&&<div className="rank100" style={{maxHeight:370,overflow:'auto'}}><table><thead><tr><th>USDT</th><th>{tr('ชุด','Group')}</th><th>UTC</th><th>{tr('แท่งนาที','Minute bars')}</th></tr></thead>
    <tbody>{Object.entries({...study.coverage,...study.final.coverage}).map(([s,c])=><tr key={s}><td>{s}</td><td>{study.coverage[s]?tr('พัฒนา','Development'):tr('ทดสอบ','Final')}</td><td>{date(c.start)} – {date(c.end-1)}</td><td>{format(c.minutes,0)}</td></tr>)}</tbody></table></div>}
  </>:<p>{failed?tr('รายงานยังไม่พร้อม','Report unavailable'):tr('กำลังโหลด','Loading')}</p>}
 </details>
}
