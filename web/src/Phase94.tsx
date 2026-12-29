import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Value={net:number;stress:number|null;dd:number|null;n:number|null;gross:number|null;cost:number|null}
type Row={name:string;positive:number;worst:number|null;stress:number|null;values:Record<string,Value>}
type Table={group:string;unit:string;windows:string[];evaluated:string[];dates:Record<string,string[]>;rows:Row[]}
type Study={phase:number;files:string[];failed:boolean;tables:Table[]}
type Report={at:number;studies:Study[];issues:Record<string,string>;excluded:number[]}

export default function Phase94(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>(),[pick,choose]=useState(75),[group,change]=useState(0)
 const [key,select]=useState(''),[query,search]=useState('')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study94.json',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(set).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const all=data?.studies??[]
 const p=all.find(x=>x.phase===pick)??all[0]
 const t=p?.tables[group]??p?.tables[0]
 const current=t?.rows.find(r=>r.name===key)??t?.rows[0]
 const labels:Record<string,string>={
  all:tr('รวม','All'),report:tr('รายงานเดิม','Reported'),dev:tr('พัฒนา','Development'),test:tr('ทดสอบ','Test'),
  train:tr('ฝึก','Training'),check:tr('ตรวจซ้ำ','Replication'),repeat:tr('ทดสอบซ้ำ','Repeat'),
  macro:tr('สัปดาห์ + วัน','Week + day'),full:tr('ครบทุกกรอบ','All frames'),
  adaptive:tr('ปรับตามตลาด','Adaptive'),confirmed:tr('ยืนยันสองสัปดาห์','Two-week confirmation'),
  'relative/stronger':tr('แข็งแรงกว่า BTC','Stronger than BTC'),cost:tr('กรองต้นทุน','Cost filter'),
  WAIT_CONFIRM:tr('ผ่านด่านแรก','Awaited confirmation'),HOLD:tr('ให้รอ','Held back'),
  cash:tr('เงินสด','Cash'),stop5:tr('หยุดขาดทุน 5%','5% stop')}
 function go(i:number,g=0,name=''){choose(i);change(g);select(name);search('')}
 const hits=all.flatMap(s=>s.tables.flatMap((b,j)=>b.rows.map(r=>({i:s.phase,j,g:b.group,name:r.name}))))
 const matches=query.trim()?hits.filter(x=>[x.i,x.g,x.name,labels[x.name]].join(' ').toLowerCase().includes(query.trim().toLowerCase())):[]
 const unit=t?.unit
 const fmt=(v?:number|null)=>v==null?'—':unit==='USDT'||unit==='slot'?f(v,2):f(100*v,2)+'%'
 const money=(v?:number|null)=><span className={v==null||!v?'':v>0?'h-up':'h-down'}>{fmt(v)}</span>
 const presets:[number,string,string][]=[[74,'all','adaptive'],[75,'all','macro'],[75,'all','full'],[89,'check','relative/stronger'],[93,'HOLD','zone / TP2']]
 const units:Record<string,string>={'%':tr('ผลตอบแทน %','Return %'),mean:tr('ผลเฉลี่ย %','Mean %'),slot:tr('USDT ต่อโอกาส','USDT per slot'),USDT:'USDT'}
 const head=(cells:string[])=><thead><tr>{cells.map(h=><th key={h}>{h}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
  <header className="desk-row flex-wrap"><strong>PAPER DESK</strong><span className="tag">94 · {tr('ย้อนหลัง','Historical')}</span>
   <a href={routes[95]}>{tr('เทียบกลยุทธ์','Compare strategies')} ↗</a>
   <a href={routes[92]}>{tr('แผนวันนี้','Daily plans')} ↗</a>
   <a href={routes[93]}>{tr('จุดเข้าออก','Entry & exit')} ↗</a>
   <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button>
  </header>
  <div className="my-6"><h1>{tr('ย้อนดูผลงานกลยุทธ์','Strategy archive')}</h1>
  {data&&<p className="hint">{time(data.at)} · {all.length} Phase · {hits.length} {tr('รายการรวมตัวเทียบและรายการซ้ำข้ามงาน','rows including controls and repeats across studies')}</p>}</div>
  {data===undefined?'…':!data||!p?<p>{tr('รายงานไม่พร้อม ใช้','Report unavailable. Run')} python -m server.phase94</p>:<>
   <div className="grid gap-3 mb-4 sm:grid-cols-2 lg:grid-cols-5">
    {presets.map(([i,g,name])=>{
     const study=all.find(x=>x.phase===i),j=study?.tables.findIndex(x=>x.group===g)??-1
     const b=study?.tables[j],r=b?.rows.find(x=>x.name===name)
     if(!b||!r)return null
     return <button key={i+name} aria-pressed={p.phase===i&&t===b&&current===r} onClick={()=>go(i,j,name)}
       className="panel panel-pad text-left hover:border-teal-400 aria-pressed:border-teal-400">
      <span className="hint">P{i} · {labels[name]??name}</span>
      <strong className="block my-2 text-xl">{r.positive} / {b.evaluated.length}</strong>
      <span className="hint">{tr('ช่วงที่บวก','Positive windows')}</span>
     </button>
    })}
   </div>
   <section className="panel panel-pad">
    <div className="flex flex-wrap items-center gap-3">
     <select className="rounded border border-slate-600 bg-slate-900 p-2" aria-label="Phase" value={p.phase} onChange={e=>go(+e.target.value)}>
      {all.map(s=><option key={s.phase} value={s.phase}>Phase {s.phase}</option>)}</select>
     <select className="rounded border border-slate-600 bg-slate-900 p-2 max-w-full" aria-label={tr('กลุ่ม','Group')} value={group} onChange={e=>go(p.phase,+e.target.value)}>
      {p.tables.map((b,j)=><option key={j} value={j}>{labels[b.group]??b.group}</option>)}</select>
     <input type="search" className="grow rounded border border-slate-600 bg-slate-900 p-2" value={query} onChange={e=>search(e.target.value)} placeholder={tr('ค้นหาทุก Phase เช่น macro, BTC','Search all phases, e.g. macro, BTC')}/>
     {routes[p.phase]&&<a className="h-up" href={routes[p.phase]}>{tr('งานต้นทาง','Source study')} ↗</a>}
    </div>
    {query.trim()&&<div className="meta-nav flex-wrap my-3"><span>{matches.length} {tr('ผลลัพธ์ แสดง 20 รายการแรก','matches, showing first 20')}</span>
     {matches.slice(0,20).map((h,k)=><button key={k} onClick={()=>go(h.i,h.j,h.name)}>P{h.i} · {h.g} · {h.name}</button>)}</div>}
    <h2 className="mt-4">Phase {p.phase} · {labels[t.group]??t.group} · {units[unit]}</h2>
    <p className="hint my-2">{tr('เรียงตามผลสุทธิช่วงที่แย่ที่สุดในตารางเดียวกัน จากมากไปน้อย ไม่รวมคอลัมน์ฝึกและพัฒนาเมื่อมีช่วงอื่น ผลขาดช่วงไม่จัดอันดับ','Rank by highest worst-window net within this table. Training and development columns are excluded when other windows exist. Incomplete rows are unranked.')}</p>
    <p className="gold">{p.failed?tr('งานเดิมไม่ผ่านเกณฑ์รวม','Original study did not pass'):tr('อันดับใช้สำรวจเท่านั้น','Exploratory ranking only')} · {t.evaluated.length===1?tr('มีเพียงชุดเดียว ยังวัดความสม่ำเสมอไม่ได้','Single sample. Stability unknown.'):tr('ช่วงเวลาอาจซ้อนกัน','Windows may overlap.')}</p>
    <div className="table-scroll"><table>
     {head(['#',tr('กดเลือกวิธี','Select method'),tr('ช่วงบวก','Positive'),tr('แย่สุด','Worst'),tr('ต้นทุนสูง แย่สุด','Worst stressed'),...t.windows.map(w=>labels[w]??w)])}
     <tbody>{t.rows.map((r,j)=><tr key={r.name}><td>{r.worst==null?'—':t.rows.findIndex(x=>x.worst===r.worst)+1}</td>
      <td><button className={current===r?'h-up':'underline'} aria-pressed={current===r} onClick={()=>select(r.name)}>{current===r?'✓ ':''}{r.name}</button></td>
      <td>{r.positive}/{t.evaluated.length}</td><td>{money(r.worst)}</td><td>{money(r.stress)}</td>
      {t.windows.map(w=><td key={w}>{money(r.values[w]?.net)}</td>)}</tr>)}</tbody></table></div>
   </section>
   <section className="panel panel-pad mt-4">
    <h2>{labels[current.name]??current.name} · {units[unit]}</h2>
    <div className="table-scroll"><table>
     {head([tr('ช่วง','Window'),'UTC',tr('ตัวอย่าง','Sample'),tr('สุทธิ','Net'),tr('ต้นทุนสูง','Stressed'),tr('ขาดทุนจากยอดสูงสุด','Drawdown')])}
     <tbody>{t.windows.map(w=>{
      const v=current.values[w]
      return <tr key={w}><td>{labels[w]??w}</td><td>{t.dates[w]?.join(' → ')??'—'}</td><td>{v?.n??'—'}</td><td>{money(v?.net)}</td><td>{money(v?.stress)}</td><td>{v?.dd==null?'—':f(100*v.dd,2)+'%'}</td></tr>
     })}</tbody></table></div>
    {t.windows.map(w=>{const v=current.values[w];return v?.gross!=null&&<p key={w}>{w} · {tr('ก่อนต้นทุน','Gross')} {money(v.gross)} − {tr('ต้นทุน','Costs')} {fmt(v.cost??(v.gross-v.net))} = {money(v.net)} USDT</p>})}
    <p className="hint mt-3">{tr('ตัวอย่างและต้นทุนอิงนิยามของแต่ละงาน เครื่องหมาย — หมายถึงไม่มีข้อมูลที่ใช้ได้ ห้ามบวกผลข้ามงาน ไม่มีการเปลี่ยนกฎแผนวันนี้','Sample and stress definitions vary by study. Dashes mark unavailable values. Do not sum across studies. Daily plan rules are unchanged.')}</p>
    <p className="hint break-all">{p.files.join(' · ')}</p>
   </section>
   <details className="panel panel-pad mt-4"><summary>{tr('ขอบเขตและรายงานที่ขาด','Coverage and missing reports')} · {Object.keys(data.issues).length}</summary>
    <p>{tr('ตรวจสรุปย้อนหลัง Phase 17–93 เว้นงานบริการ ผลติดตามสด งานวินิจฉัยและหน้าที่ไม่มีชุดกลยุทธ์เปรียบเทียบแยก','Historical summaries from 17–93. Services, forward records, diagnostics and views without separate strategy comparisons excluded')} · {data.excluded.join(', ')}</p>
    {Object.entries(data.issues).map(([i,x])=><p key={i}>Phase {i} · {x==='missing'?tr('ขาดไฟล์','Missing'):tr('ข้อมูลไม่สมบูรณ์','Invalid')}</p>)}
    <p>{tr('สร้างรายงานใหม่ในเครื่องด้วย','Rebuild locally with')} python -m server.phase94</p>
   </details>
  </>}
 </main>
}
