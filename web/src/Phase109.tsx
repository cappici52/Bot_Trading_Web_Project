import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './performance100.css'
import './phase108.css'
import './phase109.css'

type Performance={n:number;wins:number;net:number;dd:number;annual:Record<string,number>}
type Result=Performance & {size:number;signals:number;double:number;extra:Record<string,number>}
type Series={net:number;dd:number}
type History={results:Result[];extra:Record<string,{eligible:number;top20:number;first:number|null;last:number|null}>}
type Entry=[string,number,number,number,number,number,number]
type Study={version:number;plan:{dev:string[];sizes:number[]}
 base:History & {days:Record<string,Entry[]>;walk:{folds:(Performance&{year:number;size:number|null;train:number;base:number})[];base:Series;adaptive:Series;activeBase:Series}}
 extended:History}

const date=(t:number)=>new Date(t).toISOString().slice(0,10)
const day=86400000

export default function Phase109(){
 const {language,format,setLanguage}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const pct=(n:number)=>format(n*100,2)+'%'
 const value=(x:number)=><b className={x>0?'positive':x<0?'negative':''}>{pct(x)}</b>
 const [study,set]=useState<Study>()
 const [failed,fail]=useState(false)
 const [tab,select]=useState('compare')
 const [when,choose]=useState('')
 const [top,limit]=useState(10)
 useEffect(()=>{
  const controller=new AbortController()
  fetch('/study109.json',{cache:'no-store',signal:controller.signal}).then(async r=>{
   if(!r.ok)throw Error()
   const x:Study=await r.json()
   if(x.version!==1||!x.base?.days||!x.extended?.results)throw Error()
   if(!controller.signal.aborted){set(x);choose(date(Math.max(...Object.keys(x.base.days).map(Number))))}
  }).catch(()=>{if(!controller.signal.aborted)fail(true)})
  return ()=>controller.abort()
 },[])
 const size=(n:number)=>n?'Top '+n:tr('ไม่คัด','Unfiltered')
 const walk=study?.base.walk
 const rows=study?.base.days[String(Date.parse(when))]?.slice(0,top)
 const group=study?.base.results
 const labels={compare:tr('เทียบขนาดกลุ่ม','Compare sizes'),walk:'Walk-forward',day:tr('อันดับรายวัน','Daily ranks'),bias:tr('อคติจากเหรียญที่ยังอยู่','Survivorship bias')}
 function header(titles:string[]){return <thead><tr>{titles.map(k=><th key={k}>{k}</th>)}</tr></thead>}
 return <main className="offline108 study109">
  <header className="desk-row"><div><small>PAPER DESK · 109</small><h1>{tr('คัดเหรียญก่อนเข้าแผน','Historical coin selection')}</h1></div>
   <button onClick={()=>setLanguage(language==='th'?'en':'th')}>{language==='th'?'English':'ไทย'}</button></header>
  <p className="hint">Retest + BTC · 2R · 10,000 USDT · {tr('ม.ค. 2022 – ก.ค. 2025 · ข้อมูลย้อนหลังเท่านั้น','Jan 2022 – Jul 2025 · Historical only')}</p>
  <div className="desk-row">{Object.entries(labels).map(([k,label])=><button key={k} aria-pressed={tab===k} onClick={()=>select(k)}>{label}</button>)}</div>
  <a href={'?study=110&lang='+language}>110 · {tr('แยกผลต่าง Top 3 และ Top 5 รายเทรด','Explore Top 3 vs Top 5 by trade')} →</a>
  <section className="panel panel-pad lab100">
  {study&&walk&&group?<>{tab==='compare'&&<>
    <h2>{tr('พอร์ตจำลองบนกลุ่ม 40 เหรียญ','Portfolios on 40 development coins')}</h2>
    <p className="hint">{tr('จัดอันดับก่อนดูสัญญาณ ไม่มีแผนที่เข้าเกณฑ์ให้ถือเงินสด · จำนวนเทรดหลังจำกัดเงินและความเสี่ยง','Rank before checking signals. Hold cash without qualifying setups. Trades reflect cash and risk limits.')}</p>
    <div className="rank100"><table>{header([tr('กลุ่ม','Size'),tr('สัญญาณ','Setups'),tr('เทรด','Trades'),tr('ชนะ','Win rate'),tr('สุทธิ','Return'),tr('ปลายงวด USDT','Final USDT'),tr('ขาดทุนสูงสุด','Max drawdown'),tr('ต้นทุน 2 เท่า','2× costs')])}
    <tbody>{group.map(x=><tr key={x.size}><td>{size(x.size)}</td><td>{x.signals}</td><td>{x.n}</td><td>{x.n?pct(x.wins/x.n):'—'}</td><td>{value(x.net)}</td><td>{format((1+x.net)*10000,2)}</td><td>{pct(x.dd)}</td><td>{value(x.double)}</td></tr>)}</tbody></table></div>
    <h3>{tr('ผลรายปี · ปี 2025 ถึงกรกฎาคม','Yearly returns · 2025 ends in July')}</h3>
    <div className="rank100"><table>{header([tr('กลุ่ม','Size'),'2022','2023','2024','2025'])}<tbody>{group.map(x=><tr key={x.size}><td>{size(x.size)}</td>{[2022,2023,2024,2025].map(y=><td key={y}>{x.annual[y]==null?'—':value(x.annual[y])}</td>)}</tr>)}</tbody></table></div>
    <p className="hint">{tr('ใช้ข้อมูลกลุ่มเดิมของ Phase 108 · ผลรวมหลายปี ไม่ใช่ผลตอบแทนรายปีหรือการรับประกันกำไร','Reuses Phase 108 development data. Total returns are cumulative. Future gains are not assured.')}</p>
  </>}
  {tab==='walk'&&<>
    <h2>{tr('เลือกขนาดกลุ่มจากปีก่อนหน้า','Choose group size from earlier years')}</h2>
    <p>{tr('ผลเชื่อมรายปี','Linked return')} {value(walk.adaptive.net)} · {tr('ขาดทุนสูงสุดรายวัน','Daily drawdown')} {pct(walk.adaptive.dd)}</p>
    <p>{tr('ไม่คัดตลอดช่วง','Unfiltered throughout')} {value(walk.base.net)} · {tr('ไม่คัดเฉพาะปีที่เริ่มได้','Unfiltered in active years')} {value(walk.activeBase.net)}</p>
    <div className="rank100"><table>{header([tr('ปี','Year'),tr('เลือก','Choice'),tr('เทรดก่อนปีนี้','Prior trades'),tr('เทรดทดสอบ','Test trades'),tr('สุทธิ','Return'),tr('ไม่คัด','Unfiltered'),tr('ขาดทุนสูงสุด','Max drawdown')])}
    <tbody>{walk.folds.map(r=><tr key={r.year}><td>{r.year}</td><td>{r.size?size(r.size):tr('เงินสด','Cash')}</td><td>{r.size?r.train:'—'}</td><td>{r.n}</td><td>{value(r.net)}</td><td>{value(r.base)}</td><td>{pct(r.dd)}</td></tr>)}</tbody></table></div>
    <p className="hint">{tr('อย่างน้อย 30 เทรดก่อนปีทดสอบ · ใช้คะแนน Phase 108 เลือกเฉพาะ 4 ขนาด · เว้นจุดเข้า 72 ชั่วโมงท้ายรอบและเริ่มปีใหม่โดยไม่มีสถานะ','At least 30 prior trades. Phase 108 score selects among four sizes. No entries in the last 72 hours. Each year starts flat.')}</p>
  </>}
  {tab==='day'&&<>
    <h2>{tr('อันดับ ณ เวลา 07:00 น. ไทย','Ranking at 07:00 Bangkok')}</h2>
    <div className="desk-row"><label>{tr('ย้อนหลัง','Date')} <input type="date" value={when} min="2022-01-01" max="2025-07-31" onChange={e=>choose(e.target.value)}/></label>
     {[-1,1].map(n=><button key={n} disabled={!when||(n<0?when<='2022-01-01':when>='2025-07-31')} onClick={()=>choose(date(Date.parse(when)+n*day))}>{n<0?'←':'→'}</button>)}
     {study.plan.sizes.map(n=><button key={n} aria-pressed={top===n} onClick={()=>limit(n)}>{size(n)}</button>)}</div>
    <p className="hint">{tr('อันดับผู้สมัคร ไม่ใช่คำสั่งซื้อ · คะแนนไม่ได้บอกโอกาสชนะ','Candidates only. Scores are not win probabilities.')}</p>
    {rows?.length?<div className="rank100"><table>{header(['#',tr('เหรียญ','Coin'),tr('คะแนน','Score'),tr('ล้าน USDT/วัน','M USDT/day'),tr('เทียบ BTC','vs BTC'),tr('ผันผวน','Volatility'),tr('แนวโน้ม','Trend'),'Amihud ×10⁶'])}
    <tbody>{rows.map(([s,score,v,rs,vol,t,impact],i)=><tr key={s}><td>{i+1}</td><td>{s}</td><td>{format(score,2)}</td><td>{format(v/1e6,2)}</td><td>{value(rs)}</td><td>{pct(vol)}</td><td>{t}/3</td><td>{format(impact,5)}</td></tr>)}</tbody></table></div>:<p>{tr('ไม่มีอันดับวันนี้','No eligible ranking')}</p>}
    <p className="hint">{tr('ปริมาณ 25% · ผลกระทบราคาต่อมูลค่าซื้อขายต่ำ 20% · ผลตอบแทน 30 วันเทียบ BTC 25% · ทิศทาง 4 ชม./1 วัน/7 วัน 20% · ความผันผวนใกล้ 3% ต่อวัน 10%','25% turnover · 20% low price impact proxy · 25% 30-day return vs BTC · 20% direction over 4h/1d/7d · 10% proximity to 3% daily volatility')}</p>
  </>}
  {tab==='bias'&&<>
    <h2>{tr('เมื่อรวม 5 คู่ที่เลิกใช้สัญลักษณ์เดิม','Adding five discontinued or migrated pairs')}</h2>
    <div className="rank100"><table>{header([tr('กลุ่ม','Size'),'40','45',tr('ส่วนต่าง (จุดเปอร์เซ็นต์)','Change (pp)'),tr('สัญญาณคู่เก่า','Legacy setups')])}
    <tbody>{study.extended.results.map((r,i)=><tr key={r.size}><td>{size(r.size)}</td><td>{value(group[i].net)}</td><td>{value(r.net)}</td><td>{format(100*(r.net-group[i].net),2)}</td><td>{Object.values(r.extra).reduce((a,b)=>a+b,0)}</td></tr>)}</tbody></table></div>
    <div className="rank100"><table>{header([tr('คู่เก่า','Legacy pair'),tr('วันที่ผ่านเกณฑ์','Eligible days'),tr('วันใน Top 20','Top 20 days'),tr('วันสุดท้ายที่ผ่าน','Last eligible')])}<tbody>
    {Object.entries(study.extended.extra).map(([s,x])=><tr key={s}><td>{s}</td><td>{x.eligible}</td><td>{x.top20}</td><td>{x.last?date(x.last):'—'}</td></tr>)}</tbody></table></div>
    <p className="hint">{tr('ทดสอบความไวเพียง 5 คู่ ไม่ครอบคลุมทุกเหรียญที่หายไป ข้ามเส้นทางที่ข้อมูลขาดและไม่ต่อสัญลักษณ์ใหม่','A five-pair sensitivity check cannot eliminate survivorship bias. Incomplete paths are excluded and successor symbols are separate.')}</p>
  </>}</>:<p>{failed?tr('รายงานยังไม่พร้อม','Report unavailable'):tr('กำลังอ่านรายงาน','Loading local report')}</p>}
  </section>
  <p><a className="sky" href={'/?study=108&lang='+language}>← Phase 108</a></p>
 </main>
}
