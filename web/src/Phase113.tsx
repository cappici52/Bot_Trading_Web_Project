import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {PortfolioEvidence,type Study} from './Phase112'
import './phase113.css'

type Coverage={symbol:string;days:number;first:number|null;last:number|null;signals:number;kept:number;unavailable:number;missing:string[]}
type Signals={n:number;wins:number;mean:number|null}
type Frequency={activeDays:number;longestIdle:number}
type Expansion=Study & {
 version:number;days:number;cashCI:number[];coverage:Record<string,Coverage>;passed:Signals;rejected:Signals
 years:{year:number;threshold:number;signals:number;kept:number;fills:number}[]
 frequency:{base:Frequency;filtered:Frequency}
}
const date=(ms:number|null)=>ms==null?'—':new Date(ms).toISOString().slice(0,10)

export default function Phase113(){
 const {language,setLanguage,format}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Expansion>()
 const [failed,fail]=useState(false)
 const [tab,select]=useState('evidence')
 const [query,search]=useState('')
 const [filter,show]=useState('all')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study113.json',{signal:c.signal,cache:'no-store'}).then(async r=>{
   if(!r.ok)throw Error()
   const x:Expansion=await r.json()
   if(x.version!==1||!x.results?.length||Object.keys(x.coverage).length!==100)throw Error()
   if(!c.signal.aborted)set(x)
  }).catch(()=>{if(!c.signal.aborted)fail(true)})
  return ()=>c.abort()
 },[])
 const tabs={evidence:tr('ผลและความเสี่ยง','Results & risk'),screen:tr('ความถี่และสัญญาณ','Frequency & signals'),coins:tr('ข้อมูลรายเหรียญ','Coin coverage')}
 const all=Object.values(data?.coverage??{})
 const result=data?.results[0]
 const filled=(s:Coverage)=>data?.coins.groups[s.symbol]?.n??0
 const visible=all.filter(s=>s.symbol.includes(query.trim().toUpperCase())&&
   (filter==='all'||(filter==='fills'?filled(s)>0:filter==='partial'?s.days!==(data?.days??0):!s.signals)))
   .sort((a,b)=>filled(b)-filled(a)||b.signals-a.signals||a.symbol.localeCompare(b.symbol))
 const pct=(x:number|null)=>x===null?'—':format(100*x)+'%'
 const net=(x:number)=><b className={x>0?'positive':x<0?'negative':''}>{pct(x)}</b>
 const head=(titles:string[])=><thead><tr>{titles.map(t=><th key={t}>{t}</th>)}</tr></thead>
 const signals=tr('สัญญาณ','Signals'),kept=tr('ผ่านตัวกรอง','Kept'),fills=tr('เทรด','Fills')
 const base=tr('เดิม','Baseline'),filtered=tr('หลังคัด','Filtered')
 return <main className="offline108 study109 study113">
  <header className="desk-row"><div><small>PAPER DESK · 113</small><h1>{tr('ทดสอบตัวกรองกับ 100 คู่ใหม่','Entry filter on 100 new pairs')}</h1></div>
   <button onClick={()=>setLanguage(language==='th'?'en':'th')}>{language==='th'?'English':'ไทย'}</button></header>
  <a href={'?study=112&lang='+language}>← 112 · {tr('ทดสอบข้ามเหรียญ','Cross-asset check')}</a>
  <p>{tr('ม.ค. 2023 – ก.ค. 2025 · Binance Spot ย้อนหลัง · ทุนจำลอง 10,000 USDT · ใช้โมเดลเดิมที่ล็อกไว้','Jan 2023 – Jul 2025 · Binance Spot history · 10,000 simulated USDT · Frozen models')}</p>
  {data&&result?<><div className="summary113">
   <div>{tr('เหรียญที่มีสัญญาณ','Coins with signals')}<strong>{all.filter(s=>s.signals).length} / 100</strong></div>
   <div>{tr('เหรียญที่ได้เทรดหลังคัด','Coins traded after filtering')}<strong>{all.filter(filled).length} / 100</strong></div>
   <div>{tr('ผ่านเกณฑ์คัดสัญญาณ','Signals kept')}<strong>{data.kept} / {data.signals}</strong></div>
   <div>{tr('เข้าเทรดหลังคัด','Filtered fills')}<strong>{result.filtered.n}</strong></div>
  </div>
  <div className="desk-row">{Object.entries(tabs).map(([k,t])=><button key={k} aria-pressed={tab===k} onClick={()=>select(k)}>{t}</button>)}</div>
  <section className="panel panel-pad lab100">
   {tab==='evidence'&&<>
    <p>{tr('ผลตอบแทนสุทธิหลังคัดเทียบการถือเงินสด · ช่วง 95%','Filtered net return vs cash · 95% interval')} {pct(data.cashCI[0])} {tr('ถึง','to')} {pct(data.cashCI[2])}
     {data.cashCI[0]<=0&&data.cashCI[2]>=0&&<strong> · {tr('ยังแยกผลจากศูนย์ไม่ได้','Includes zero')}</strong>}</p>
    <PortfolioEvidence study={data}/>
   </>}
   {tab==='screen'&&<>
    <h2>{tr('จากสัญญาณถึงการเข้าเทรด','From signals to fills')}</h2>
    <p>{tr('ผ่านตัวกรองแล้วแต่เข้าไม่ได้เพราะข้อจำกัดของพอร์ต','Kept but excluded by portfolio limits')} · {data.kept-result.filtered.n}</p>
    <div className="rank100"><table>{head([tr('ปี','Year'),tr('เกณฑ์คะแนน','Cutoff'),signals,kept,fills,base,filtered])}
     <tbody>{data.years.map((y,i)=><tr key={y.year}><td>{y.year}</td><td>{pct(y.threshold)}</td><td>{y.signals}</td><td>{y.kept}</td><td>{y.fills}</td><td>{net(result.base.annual[i])}</td><td>{net(result.filtered.annual[i])}</td></tr>)}</tbody></table></div>
    <h2>{tr('ผลต่อสัญญาณก่อนจำกัดเงินทุน','Signal outcomes before capital limits')}</h2>
    <div className="rank100"><table>{head([tr('กลุ่ม','Group'),signals,tr('กำไร','Wins'),tr('อัตราชนะ','Win rate'),tr('สุทธิเฉลี่ย','Mean net')])}
     <tbody>{[data.passed,data.rejected].map((s,i)=><tr key={i}><td>{i?tr('ตัดออก','Rejected'):kept}</td><td>{s.n}</td><td>{s.wins}</td><td>{s.n?pct(s.wins/s.n):'—'}</td><td>{pct(s.mean)}</td></tr>)}</tbody></table></div>
    <h2>{tr('ความถี่ตามวันปิดเทรด UTC','Frequency by UTC exit day')}</h2>
    <div className="rank100"><table>{head([tr('พอร์ต','Portfolio'),tr('วันที่มีการปิดเทรด','Days with exits'),tr('ช่วงยาวสุดที่ไม่มีการปิดเทรด (วัน)','Longest gap without exits (days)')])}
     <tbody>{[data.frequency.base,data.frequency.filtered].map((s,i)=><tr key={i}><td>{i?filtered:base}</td><td>{s.activeDays} / {data.days}</td><td>{s.longestIdle}</td></tr>)}</tbody></table></div>
    <p className="hint">{tr('ช่วงที่ไม่มีการปิดเทรดอาจยังถือสถานะอยู่ ปี 2025 มีเพียง 7 เดือน','Positions can remain open on days without exits. 2025 covers seven months.')}</p>
   </>}
   {tab==='coins'&&<>
    <h2>{tr('ความครบถ้วนของข้อมูล','Data coverage')} · {visible.length}/100</h2>
    <div className="desk-row"><input aria-label={tr('ค้นหาเหรียญ','Search coins')} placeholder={tr('ค้นหาเหรียญ','Search coins')} value={query} onChange={e=>search(e.target.value)}/>
    {Object.entries({all:tr('ทั้งหมด','All'),fills:tr('เข้าเทรด','Traded'),zero:tr('ไม่มีสัญญาณ','No signals'),partial:tr('วันไม่ครบ','Partial history')}).map(([k,t])=><button key={k} aria-pressed={filter===k} onClick={()=>show(k)}>{t}</button>)}</div>
    <div className="rank100"><table>{head([tr('คู่','Pair'),tr('วันครบ','Full days'),tr('วันแรก','First'),tr('วันสุดท้าย','Last'),signals,kept,fills,tr('สุทธิ USDT','Net USDT')])}
     <tbody>{visible.map(s=><tr key={s.symbol}><td>{s.symbol}</td><td>{s.days}/{data.days}</td><td>{date(s.first)}</td><td>{date(s.last)}</td><td>{s.signals}</td><td>{s.kept}</td><td>{filled(s)}</td><td>{filled(s)?format(data.coins.groups[s.symbol].net):'—'}</td></tr>)}</tbody></table></div>
    <p>{tr('สัญญาณที่ขาดข้อมูลก่อนเข้าและถูกตัดออก','Excluded signals with missing features')} · {all.reduce((n,s)=>n+s.unavailable,0)}</p>
    <details><summary>{tr('เดือนที่ไม่มีไฟล์ รวมช่วงสะสมประวัติปี 2022','Missing files by month, including 2022 warm-up')}</summary>
     {visible.filter(s=>s.missing.length).map(s=><p key={s.symbol}>{s.symbol} · {s.missing.join(', ')}</p>)}
     {!visible.some(s=>s.missing.length)&&<p>—</p>}
    </details>
   </>}
   <p className="hint">{tr('เฉพาะ 100 คู่ที่เลือกเพิ่ม ไม่รวม 50 คู่เดิม ข้อมูลขาดช่วงและช่วงสะสมประวัติอาจลดจำนวนสัญญาณ ใช้ขั้นราคาจำลองคงที่ ผลย้อนหลังไม่รับประกันกำไร','Only the additional 100 pairs. Gaps and warm-up can limit signals. Fixed research tick sizes. Historical performance does not guarantee profits.')}</p>
  </section></>:<p>{failed?tr('ไม่พบรายงานฉบับครบในเครื่อง ดู README.th.md','Complete local report unavailable. See README.md'):tr('กำลังโหลด…','Loading…')}</p>}
 </main>
}
