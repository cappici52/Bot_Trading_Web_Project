import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './performance100.css'
import './phase108.css'
import './phase109.css'

type Stats={n:number;wins:number;net:number;dd:number;annual:number[];longest:number;worst:number}
type Groups={share:number|null;groups:Record<string,{n:number;net:number}>}
export type Study={signals:number;kept:number;ci:number[];checks:Record<string,boolean>
 results:{scale:number;base:Stats;filtered:Stats}[];coins:Groups;months:Groups}
type Report={version:number;cross:Study;dev:Study}

export default function Phase112(){
 const {language,setLanguage}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report>()
 const [cross,choose]=useState(true)
 const [failed,fail]=useState(false)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study112.json',{signal:c.signal,cache:'no-store'}).then(async r=>{
   if(!r.ok)throw Error()
   const x:Report=await r.json()
   if(x.version!==1||!x.cross?.results?.length||!x.dev?.results?.length)throw Error()
   if(!c.signal.aborted)set(x)
  }).catch(()=>{if(!c.signal.aborted)fail(true)})
  return ()=>c.abort()
 },[])
 const study=cross?data?.cross:data?.dev
 return <main className="offline108 study109">
  <header className="desk-row"><div><small>PAPER DESK · 112</small><h1>{tr('ทดสอบโมเดลข้ามเหรียญ','Cross-asset model check')}</h1></div>
   <button onClick={()=>setLanguage(language==='th'?'en':'th')}>{language==='th'?'English':'ไทย'}</button></header>
  <a href={'?study=111&lang='+language}>← 111 · {tr('คัดจุดเข้า','Entry quality')}</a>
  <p>{tr('ย้อนหลังเท่านั้น · ทุนจำลอง 10,000 USDT · โมเดลเดิมจาก Phase 111 ไม่มีการปรับเกณฑ์หรือเปิดใช้งานเทรด','Historical only · 10,000 simulated USDT · Frozen Phase 111 models. No tuning or deployment.')}</p>
  <div className="desk-row"><button aria-pressed={cross} onClick={()=>choose(true)}>{tr('ทดสอบ 10 เหรียญ','10 test coins')}</button>
   <button aria-pressed={!cross} onClick={()=>choose(false)}>{tr('ชุดพัฒนา 40 เหรียญ','40 development coins')}</button></div>
  <div><a href={'?study=113&lang='+language}>113 · {tr('ทดสอบเพิ่ม 100 คู่','100 additional pairs')} →</a></div>
  {study?<section className="panel panel-pad lab100">
   <p>{cross?tr('ส.ค. 2024 – ก.ค. 2025 · เหรียญนอกชุดฝึก เคยประเมินใน Phase 108','Aug 2024 – Jul 2025 · Excluded from training, previously studied in Phase 108'):tr('ม.ค. 2023 – ก.ค. 2025 · ทดสอบทีละปีบนชุดพัฒนา','Jan 2023 – Jul 2025 · Annual development folds')}</p>
   <PortfolioEvidence study={study}/>
  </section>:<p>{failed?tr('ไม่พบรายงานในเครื่อง ดู README.th.md','Report unavailable. See README.md'):tr('กำลังโหลด…','Loading…')}</p>}
 </main>
}

export function PortfolioEvidence({study}:{study:Study}){
 const {language,format}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [monthly,toggle]=useState(false)
 const current=study.results[0]
 const group=monthly?study.months:study.coins
 const pct=(x:number|null)=>x===null?'—':format(x*100)+'%'
 const net=(x:number)=><b className={x>0?'positive':x<0?'negative':''}>{pct(x)}</b>
 const head=(titles:string[])=><thead><tr>{titles.map(t=><th key={t}>{t}</th>)}</tr></thead>
 const labels:Record<string,string>={
  minimum:tr('เข้าอย่างน้อย 50 เทรด','At least 50 fills'),
  double:tr('กำไรเมื่อต้นทุนเพิ่มสองเท่า','Profitable at double costs'),
  advantage:tr('ขอบล่างของผลต่าง 95% สูงกว่าศูนย์','Lower 95% bound above zero'),
  coins:tr('เหรียญเดียวไม่เกินครึ่งของกำไร','Single coin share ≤ 50%'),
  months:tr('เดือนเดียวไม่เกินครึ่งของกำไร','Single month share ≤ 50%')}
 const coin=tr('เหรียญ','Coin'),month=tr('เดือนที่ปิด UTC','Exit month UTC')
 const trades=tr('เทรด','Trades')
 return <>
   <h2>{tr('ผ่านเกณฑ์','Checks passed')} {Object.values(study.checks).filter(Boolean).length}/5 · {tr('ผลสุทธิเดิม → หลังคัด','Net return before → after filtering')} {net(current.base.net)} → {net(current.filtered.net)}</h2>
   <p>{tr('ผ่านตัวกรอง','Kept')} {study.kept}/{study.signals} · {tr('ชนะต่อเทรดที่เข้า','Wins per fill')} {current.filtered.wins}/{current.filtered.n}
    {current.filtered.n<50&&<strong className="negative"> · {tr('ตัวอย่างน้อยเกินไป','Too few trades')}</strong>}</p>
   <div className="rank100"><table>{head([tr('เกณฑ์วิจัย','Research checks'),tr('ค่าที่พบ','Observed'),tr('ผล','Result')])}
    <tbody>{Object.entries(study.checks).map(([k,ok])=><tr key={k}><td style={{whiteSpace:'normal'}}>{labels[k]}</td>
     <td>{({minimum:current.filtered.n,double:pct(study.results[2].filtered.net),advantage:format(study.ci[0]*100)+' pp',coins:pct(study.coins.share),months:pct(study.months.share)} as Record<string,string|number>)[k]}</td>
     <td className={ok?'positive':'negative'}>{ok?tr('ผ่าน','Pass'):tr('ไม่ผ่าน','Fail')}</td></tr>)}</tbody></table></div>
   <p>{tr('ผลต่างหลังคัดลบพอร์ตเดิม · ช่วง 95%','Filtered minus baseline · 95% interval')} {format(study.ci[0]*100)} {tr('ถึง','to')} {format(study.ci[2]*100)} {tr('จุดเปอร์เซ็นต์ · สุ่มช่วง 7 วันคู่กัน 2,000 รอบ','percentage points · 2,000 paired 7-day block resamples')}</p>
   <h2>{tr('ต้นทุนและการขาดทุนต่อเนื่อง','Costs and losing streaks')}</h2>
   <div className="rank100"><table>{head([tr('ต้นทุน','Cost'),tr('พอร์ต','Portfolio'),trades,tr('ชนะ','Wins'),tr('สุทธิ','Net'),tr('ขาดทุนสูงสุดรายวัน','Daily max DD'),tr('แพ้ติดกันสูงสุด','Longest loss run'),tr('ชุดแพ้หนักสุด USDT','Worst run USDT')])}
    <tbody>{study.results.flatMap(r=>[r.base,r.filtered].map((s,i)=><tr key={r.scale+'-'+i}><td>{r.scale}×</td><td>{i?tr('หลังคัด','Filtered'):tr('เดิม','Base')}</td>
     <td>{s.n}</td><td>{s.wins}</td><td>{net(s.net)}</td><td>{pct(s.dd)}</td><td>{s.longest}</td><td>{format(s.worst)}</td></tr>))}</tbody></table></div>
   <h2>{tr('กำไรกระจุกตัวแค่ไหน · หลังคัด ต้นทุนปกติ','Concentration · filtered at normal costs')}</h2>
   <div className="desk-row"><button aria-pressed={!monthly} onClick={()=>toggle(false)}>{coin}</button><button aria-pressed={monthly} onClick={()=>toggle(true)}>{month}</button></div>
   <p className="hint">{tr('คิดสัดส่วนจากผลรวมของกลุ่มที่มีกำไร เดือนที่ไม่มีเทรดจะไม่แสดง','Shares use the sum of profitable groups. Months without exits are omitted.')}</p>
   <div className="rank100"><table>{head([monthly?month:coin,trades,tr('สุทธิ USDT','Net USDT')])}
    <tbody>{Object.entries(group.groups).sort(([a,x],[b,y])=>monthly?a.localeCompare(b):y.net-x.net).map(([k,v])=><tr key={k}><td>{k}</td><td>{v.n}</td><td className={v.net<0?'negative':v.net>0?'positive':''}>{format(v.net)}</td></tr>)}</tbody></table></div>
 </>
}
