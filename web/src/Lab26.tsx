import {useEffect,useState} from 'react'
import {FlaskConical} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type M=number|null
type Group={label:string;n:number;wins:number;net:number}
type Row={name:string;n:number;net:M;pf:M;total:M;dd:M;lower:M;loss:M;p5:M;p95:M;stress:M
 checks:Record<string,boolean>;periods:Group[];regimes:Group[];exits:Group[];assets:Group[]}
type Data={error:boolean;live:boolean;passed:string[];journal:{method:string;entries:number;closed:number;pnl:M}[]
 result?:{dev:Row[];held:Row[];coverage:Record<string,number>;device:{ms:Record<string,number>;selected:string}}
 audit?:{rows:{name:string;n:number;votes:Group[];outcomes:Group[];regimes:Group[]}[]}}

export default function Lab26(){
 const {language,setLanguage,t,format}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Data>()
 const [failed,fail]=useState(false)
 const [held,select]=useState(true)
 const [index,pick]=useState(0)
 const [prior,choose]=useState('LightGBM-1d')
 useEffect(()=>{
   let active=true,id=0
   const c=new AbortController()
   async function load(){
     try{
       const r=await fetch('/api/robustness',{cache:'no-store',signal:c.signal})
       if(!r.ok)throw Error()
       const v=await r.json() as Data
       if(active){set(v);fail(false)}
       if(v.result&&!v.passed.length)return
     }catch{if(active)fail(true)}
     if(active)id=window.setTimeout(load,5000)
   }
   void load()
   return ()=>{active=false;c.abort();clearTimeout(id)}
 },[])
 const d=data?.result,rows=held?d?.held:d?.dev,x=rows?.[index],a=data?.audit?.rows.find(r=>r.name===prior)
 const pct=(n:M)=>n==null?'—':format(100*n)+'%'
 const color=(n:M)=>n==null?'':n>0?'h-up':n<0?'h-down':''
 const names:Record<string,string>={trend:tr('ตามแนวโน้ม','Trend'),weekly:tr('ยืนยันรายสัปดาห์','Weekly filter'),meta:'Meta-labeling',ensemble:tr('เฉลี่ย 3 โมเดล','Ensemble'),
   up:tr('ขึ้น','Up'),down:tr('ลง','Down'),range:tr('ออกข้าง','Range'),gap:tr('เปิดข้ามจุดหยุด','Gap stop'),stop:tr('หยุดขาดทุน','Stop'),time:tr('ครบเวลา','Time'),target:tr('ถึงเป้า','Target'),trail:tr('เลื่อนจุดหยุด','Trailing'),
   win:tr('กำไร','Win'),loss:tr('ขาดทุนก่อนต้นทุน','Gross loss'),cost:tr('เสียกำไรเพราะต้นทุน','Costs erased gain'),'-1':tr('ข้อมูลไม่พอ','Incomplete')}
 const checks:Record<string,string>={count:'N ≥ 300',factor:'PF ≥ 1.50',dd:'DD ≤ 12%',profit:tr('สุทธิบวก','Positive net'),stress:tr('ต้นทุนเพิ่ม 50% ยังบวก','Positive at +50% costs'),interval:tr('ขอบล่างหลังปรับ > 0','Adjusted lower bound > 0'),periods:tr('บวกทั้ง 3 ช่วง','All periods positive')}
 const heads=(cols:string[])=><thead><tr>{cols.map(c=><th key={c}>{c}</th>)}</tr></thead>
 const net=tr('เฉลี่ยสุทธิ','Mean net'),regime=tr('ตลาด','Regime')
 const groups=(title:string,g:Group[])=><div className="table-scroll"><table>{heads([title,'N',tr('ชนะ','Wins'),net])}
  <tbody>{g.map(v=><tr key={v.label}><td>{v.label.length===13?new Date(+v.label).getUTCFullYear():names[v.label]??v.label}</td>
  <td>{v.n}</td><td>{v.wins}</td><td className={color(v.net)}>{pct(v.net)}</td></tr>)}</tbody></table></div>
 const metric=(label:string,value:M)=><div><dt>{label}</dt><dd>{pct(value)}</dd></div>
 const unavailable=tr('ข้อมูลไม่พร้อม','Unavailable')
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row flex-wrap"><FlaskConical className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 26</span>
 <a href="http://127.0.0.1:8790/">{t('Phase 27 · Portfolio rotation')} ↗</a>
 <a href="http://127.0.0.1:8788/">{t('Phase 25 · Strategy tests')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{t('Phase 26 · Robustness')}</h1>
 <p>Binance Spot · 2021-01-01 – 2024-08-30 UTC · {tr('เงินจำลองเท่านั้น','Paper only')}</p></div>
 {d&&<strong className={data?.passed.length?'h-up':'gold'}>{tr('ผ่านทั้งสองชุด','Passed both')} {data?.passed.length} / 4</strong>}</div>
 {failed||data?.error?<p className="gold" role="alert">{unavailable} · data/phase26/service.log</p>:!d||!x?<p>{tr('กำลังเตรียมข้อมูลและทดสอบ','Preparing data and tests')}</p>:<>
 <section className="panel panel-pad"><div className="desk-row flex-wrap">
 <h2>Forward Test · {data?.passed.length?data.live?tr('รับข้อมูลสด','Receiving feed'):unavailable:tr('ไม่มีตัวผ่าน ยังไม่เปิดสถานะ','No qualifiers. No entries.')}</h2>
 <div className="ms-auto flex flex-wrap gap-2">{[false,true].map(v=><button key={String(v)} aria-pressed={held===v} className={held===v?'gold':''} onClick={()=>select(v)}>
 {v?tr('10 คู่ที่กันไว้','10 held-out pairs'):tr('40 คู่พัฒนา','40 development pairs')}</button>)}</div></div>
 {data?.journal.map(j=><p key={j.method}>{names[j.method]} · {tr('เข้า / ปิด','Entries / closed')} {j.entries} / {j.closed} · P&amp;L {j.pnl==null?'—':format(j.pnl)} USDT</p>)}
 <p className="hint">{tr('เลือกวิธีในตารางเพื่อดูผลรายปีและสาเหตุที่ไม่ผ่าน ชุดทดสอบใช้คนละเหรียญแต่ช่วงเวลาเดียวกัน ผลย้อนหลังไม่รับประกันกำไร','Select a method for annual results and checks. Both panels share dates but have disjoint assets. Historical performance does not guarantee profits.')}</p>
 <div className="table-scroll"><table>{heads([tr('วิธี','Method'),'N',net,tr('สะสม','Cumulative'),'PF','DD',tr('ต้นทุนสูง','Stress')])}
 <tbody>{rows?.map((r,i)=><tr key={r.name}>
 <td><button aria-pressed={i===index} className={i===index?'gold':''} onClick={()=>pick(i)}>{i===index?'▸ ':''}{names[r.name]}</button></td>
 <td>{r.n}</td><td className={color(r.net)}>{pct(r.net)}</td><td className={color(r.total)}>{pct(r.total)}</td><td>{r.pf?.toFixed(3)??'—'}</td><td>{pct(r.dd)}</td><td>{pct(r.stress)}</td>
 </tr>)}</tbody></table></div>
 <p className="hint">{tr('เฉลี่ยต่อส่วนทุนหลังปรับความเสี่ยง หักต้นทุน 0.30% ของมูลค่าที่เทรด และทดสอบซ้ำที่ 0.45%','Mean per risk-sized sleeve. Costs are 0.30% of traded value and 0.45% under stress.')}</p>
 </section>
 <section className="panel panel-pad"><h2>{names[x.name]} · Monte Carlo × 10,000</h2>
 <div className="flex flex-wrap gap-3 my-3">{Object.entries(x.checks).map(([k,ok])=><span className={ok?'h-up':'h-down'} key={k}>{ok?'✓':'✕'} {checks[k]}</span>)}</div>
 <dl className="hz-list">{metric(tr('ขอบล่างค่าเฉลี่ยหลังปรับ','Adjusted mean floor'),x.lower)}{metric(tr('สัดส่วนเส้นทางขาดทุน','Loss paths'),x.loss)}
 {metric(tr('ผลสะสม P5','Cumulative P5'),x.p5)}{metric(tr('ผลสะสม P95','Cumulative P95'),x.p95)}</dl>
 <p className="hint">{tr('สุ่มเป็นกลุ่ม 14 วันพร้อมกันทุกคู่ เครื่องหมาย — หมายถึงข้อมูลไม่พอหรือคำนวณไม่ได้ ปี 2024 ถึงเดือนสิงหาคม','Joint 14-day blocks. A dash indicates insufficient data or an undefined metric. 2024 ends in August.')}</p>
 <div className="grid gap-3 md:grid-cols-3 min-w-0">{groups(tr('ปี','Year'),x.periods)}{groups(regime,x.regimes)}{groups(tr('การออก','Exit'),x.exits)}</div>
 <details><summary>{tr('ผลแยกตามคู่','Per-pair results')}</summary>{groups(tr('คู่','Pair'),x.assets)}</details></section>
 {a&&<section className="panel panel-pad"><div className="desk-row flex-wrap"><h2>{tr('ตรวจซ้ำ Phase 25','Phase 25 replay')} · {a.n}</h2>
 <select className="bg-slate-900 ms-auto" aria-label="Phase 25" value={prior} onChange={e=>choose(e.target.value)}>{data?.audit?.rows.map(r=><option key={r.name}>{r.name}</option>)}</select></div>
 <p className="hint">{tr('นับกรอบเวลาที่ราคาขึ้นใน 8 แท่งปิดล่าสุด จาก 15 นาที 1 ชม. 4 ชม. และ 1 วัน','Positive eight-bar returns across closed 15m, 1h, 4h and daily bars.')}</p>
 <div className="grid gap-3 md:grid-cols-3 min-w-0">{groups(tr('ผล','Result'),a.outcomes)}{groups(tr('กรอบบวก','Positive frames'),a.votes)}{groups(regime,a.regimes)}</div></section>}
 <details className="panel panel-pad"><summary>{tr('ข้อมูลและเวลาเทรน','Data and training time')} · {Object.values(d.coverage).reduce((m,v)=>m+v,0)} · XGBoost {d.device.selected.toUpperCase()}</summary>
 <p>{Object.entries(d.device.ms).map(([k,v])=>k+' '+format(v)+' ms').join(' · ')}</p>
 <div className="grid grid-cols-2 md:grid-cols-4">{Object.entries(d.coverage).map(([s,n])=><span key={s}>{s} · {n}/1338</span>)}</div></details>
 </>}
 </main>
}
