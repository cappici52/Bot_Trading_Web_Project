import {useEffect,useState} from 'react'
import {FlaskConical} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Group={label:string;n:number;net:number}
type Metric=number|null
type Row={method:string;frame:string;n:number;pf:Metric;dd:Metric;stress:Metric;net:Metric;lower:Metric;adjusted:Metric;total:Metric
 passed:boolean;checks:Record<string,boolean>;symbols:Group[];folds:Group[];regimes:Group[]}
type Data={error:boolean;live:boolean;passed:number;result?:{trials:number;rows:Row[]
 audit?:{n:number;gross:number;net:number;cost:number;periods:{start:number;n:number;net:number;held:boolean}[]}}
 depth:{s:string;n:number;at:number;mean:number}[];journal:{strategy:string;entries:number;closed:number;pnl:Metric}[]}

export default function Lab25(){
 const {language,setLanguage,t,format,timestamp}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Data>()
 const [failed,fail]=useState(false)
 const [idx,pick]=useState(0)
 useEffect(()=>{
   let active=true,id=0
   const controller=new AbortController()
   async function load(){
     try{
       const r=await fetch('/api/lab',{cache:'no-store',signal:controller.signal})
       if(!r.ok)throw Error()
       const v=await r.json()
       if(active){set(v);fail(false)}
     }catch{if(active)fail(true)}
     if(active)id=window.setTimeout(load,5000)
   }
   void load()
   return ()=>{active=false;controller.abort();clearTimeout(id)}
 },[])
 const d=data?.result,a=d?.audit,x=d?.rows[idx]
 const pct=(v:Metric)=>v==null?'—':format(v*100)+'%'
 const tone=(v:Metric)=>v==null?'':v>0?'h-up':v<0?'h-down':''
 const names:Record<string,string>={trend:tr('ตามแนวโน้ม','Trend'),breakout:tr('ทะลุแนวต้าน','Breakout'),bounce:tr('เด้งจากแนวรับ','Bounce'),flow:tr('แรงซื้อ','Flow'),logistic:'Logistic',
 up:tr('ขาขึ้น','Up'),down:tr('ขาลง','Down'),range:tr('ออกข้าง','Range')}
 const checks:Record<string,string>={count:'N ≥ 100',profit:tr('กำไรสุทธิ','Positive net'),factor:'PF > 1.30',drawdown:'DD ≤ 15%',stress:tr('เพิ่มต้นทุน 50% แล้วยังบวก','Positive at +50% costs'),interval:tr('ขอบล่าง 95% > 0','95% lower bound > 0'),multiple:tr('ผ่านหลังปรับ 28 การทดสอบ','Passes 28-test correction'),assets:tr('คู่ที่กันไว้บวกรวม','Unseen group positive'),periods:tr('บวกครบ 3 ช่วง','All 3 periods positive')}
 const head=(cols:string[])=><thead><tr>{cols.map(v=><th key={v}>{v}</th>)}</tr></thead>
 const net=tr('เฉลี่ยสุทธิ','Mean net')
 const strategy=(r:Row)=>(names[r.method]??r.method)+' · '+r.frame
 const groups=(label:string,rows:Group[])=><div className="table-scroll"><table>{head([label,'N',net])}<tbody>
   {rows.map(g=><tr key={g.label}><td>{/^\d+$/.test(g.label)?new Date(Number(g.label)).toISOString().slice(0,10):names[g.label]??g.label}</td><td>{g.n}</td><td className={tone(g.net)}>{pct(g.net)}</td></tr>)}
 </tbody></table></div>
 const unavailable=tr('ข้อมูลไม่พร้อม','Unavailable')
 return <main className="workspace hz meta mx-auto">
  <header className="desk-row flex-wrap"><FlaskConical className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 25</span>
   <a href="http://127.0.0.1:8789/">{t('Phase 26 · Robustness')} ↗</a>
   <a href="http://127.0.0.1:8787/">{t('Phase 24 · Market scanner')} ↗</a>
   <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
  <div className="workspace-header flex-wrap"><div><h1>{t('Phase 25 · Strategy tests')}</h1>
   <p>Binance Spot · 2024-01-01 – 2024-07-31 UTC · {tr('เงินจำลองเท่านั้น','Paper only')}</p></div>
   {d&&<strong className={data?.passed?'h-up':'gold'}>{tr('ผ่านเกณฑ์','Passed')} {data?.passed} / {d.trials}</strong>}</div>
  {failed||data?.error?<p role="alert" className="gold">{unavailable} · data/phase25/service.log</p>:!d?<p>{tr('กำลังตรวจประวัติและทดสอบ','Preparing historical tests')}</p>:<>
   <section className="panel panel-pad"><h2>Forward Test · {data?.passed?data.live?tr('รับข้อมูลสด','Receiving feed'):unavailable:tr('ยังไม่มีตัวผ่าน จึงไม่เปิดสถานะ','No qualifying strategies. Entries disabled.')}</h2>
    {data?.journal.map(j=><p key={j.strategy}>{j.strategy} · {tr('เข้า / ปิด','Entries / closed')} {j.entries} / {j.closed} · P&amp;L {j.pnl==null?'—':format(j.pnl)} USDT</p>)}
    {a&&<details><summary>Phase 24 · {a.n} {tr('สัญญาณ','signals')} · {tr('ก่อนหักต้นทุน','Gross')} {pct(a.gross)} · {tr('ต้นทุน','Costs')} {pct(a.cost)} · {net} {pct(a.net)}</summary>
     {groups(tr('ปี / กลุ่ม','Year / group'),a.periods.map(p=>({...p,label:new Date(p.start).getUTCFullYear()+' · '+(p.held?tr('คู่ใหม่','Unseen'):tr('คู่เดิม','Seen'))})))}</details>}
   </section>
   {x&&<section className="panel panel-pad"><div className="desk-row flex-wrap"><h2>{strategy(x)}</h2>
    <span className="hint">95% {tr('ขอบล่าง','lower')} {pct(x.lower)} · {tr('หลังปรับ','Adjusted')} {pct(x.adjusted)}</span></div>
    <div className="flex flex-wrap gap-3 my-3">{Object.entries(x.checks).map(([k,ok])=><span key={k} className={ok?'h-up':'h-down'}>{ok?'✓':'✕'} {checks[k]}</span>)}</div>
    <div className="grid gap-3 md:grid-cols-3 min-w-0">
     {groups(tr('เริ่มทดสอบ','Fold start'),x.folds)}{groups(tr('คู่','Pair'),x.symbols)}{groups(tr('สภาวะ','Regime'),x.regimes)}
    </div></section>}
   <section className="panel panel-pad"><h2>{tr('เลือกกลยุทธ์เพื่อดูผลด้านบน','Select a strategy for details above')}</h2>
    <p className="hint">{tr('เรียงตามผ่านเกณฑ์ จำนวนสัญญาณถึง 100 และค่าเฉลี่ยสุทธิ ถือ 4 แท่ง ต้นทุนไปกลับ 0.30% และ 0.45% กัน SOL และ XRP ออกจากการฝึก ผลย้อนหลังไม่รับประกันกำไร','Ranked by qualification, reaching 100 signals and mean net. Four bars per trade, 30 and 45 bp costs. SOL and XRP excluded from fitting. Historical results do not guarantee profits.')}</p>
    <div className="table-scroll" style={{maxHeight:460,overflow:'auto'}}><table>
     {head([tr('กลยุทธ์','Strategy'),'N',net,tr('เพิ่มต้นทุน','Stress'),'PF','DD',tr('สะสม','Cumulative'),tr('ผ่าน','Passed')])}
     <tbody>{d.rows.map((r,i)=><tr key={strategy(r)}>
      <td><button aria-pressed={idx===i} className={idx===i?'gold':''} onClick={()=>pick(i)}>{idx===i?'▸ ':''}{strategy(r)}</button></td>
      <td>{r.n}</td><td className={tone(r.net)}>{pct(r.net)}</td><td>{pct(r.stress)}</td><td>{r.pf==null?'—':r.pf.toFixed(3)}</td>
      <td>{pct(r.dd)}</td><td>{pct(r.total)}</td><td>{r.passed?'✓':'✕'}</td></tr>)}</tbody></table></div>
   </section>
   <section className="panel panel-pad"><h2>{tr('สมุดคำสั่งที่เก็บจริง','Recorded order books')}</h2>
    <p className="hint">{tr('เฉลี่ยแรงซื้อสุทธิ 10 ระดับจากไม่เกิน 120 ตัวอย่างล่าสุด แยกจากการทดสอบย้อนหลัง','Mean top-10 imbalance over up to 120 recorded samples, separate from the backtest.')}</p>
    {data?.depth.length?<div className="table-scroll"><table>{head([tr('คู่','Pair'),'N',tr('แรงซื้อสุทธิ','Imbalance'),tr('บันทึกล่าสุด','Last recorded')])}
     <tbody>{data.depth.map(r=><tr key={r.s}><td>{r.s}</td><td>{r.n}</td><td className={tone(r.mean)}>{pct(r.mean)}</td><td>{timestamp(r.at)}</td></tr>)}</tbody></table></div>:unavailable}
   </section></>}
 </main>
}
