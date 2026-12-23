import {useEffect,useState} from 'react'
import {ChartSpline} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Row={net:number;stress:number;dd:number;sharpe:number|null;upside:number|null;relief:number|null;paid:number;turnover:number;exposure:number;
 checks:Record<string,boolean>;periods:number[];states:Record<string,{hours:number;net:number}>;mc:null|{loss:number;beat:number;p5:number;p95:number}}
type Example={at:number;state:string;weights:Record<string,number>;cash:number;up:number|null;down:number|null;shock:boolean;scale:number|null}
type Report={start:number;end:number;missing:number;rows:Record<string,Row>;boundaries:number[];chart:Record<string,number>[];examples:Example[]}
type Snapshot={study:Report;plan?:{warm:number;start:number;end:number;release:number};error:boolean;final?:Report&{insufficient:boolean;coverage:number}}

export default function Adaptive23(){
 const {language,setLanguage,t,format,timestamp}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Snapshot>()
 const [error,fail]=useState(false)
 const [key,pick]=useState('adaptive')
 const [state,choose]=useState('strong')
 const [future,show]=useState(false)
 useEffect(()=>{
   const a=new AbortController()
   async function load(){
     try{
       const r=await fetch('/api/allocation',{cache:'no-store',signal:a.signal})
       if(!r.ok)throw Error()
       const v=await r.json()
       if(!v.study)throw Error()
       set(v);fail(false)
     }catch{if(!a.signal.aborted)fail(true)}
   }
   void load()
   const id=setInterval(load,60000)
   return ()=>{a.abort();clearInterval(id)}
 },[])
 const names:Record<string,string>={
  hold:'Buy & Hold 100%',hold80:'Buy & Hold 80%',cash:tr('เงินสด','Cash'),equal:tr('แบ่งเท่ากัน','Equal core'),
  rank:tr('ถ่วงตามแรงส่ง','Relative strength'),unbanded:tr('ปรับทุกชั่วโมง','Hourly rebalance'),adaptive:tr('ปรับเมื่อจำเป็น','Adaptive bands'),
  strong:tr('ขึ้นแรง','Strong up'),up:tr('ขาขึ้น','Up'),range:tr('ออกข้าง','Range'),down:tr('ขาลง','Down'),crash:tr('ร่วงแรง','Crash'),unknown:tr('ข้อมูลไม่พอ','Unknown'),
  capture:tr('รับผลบวก ≥ 70%','Upside ≥ 70%'),drawdown:tr('ลด DD ≥ 30%','DD reduction ≥ 30%'),
  sharpe:tr('Sharpe สูงกว่าซื้อถือ','Sharpe above hold'),cost:tr('บวกทั้งต้นทุนปกติและสูง','Positive at both cost levels')}
 const available=data?.final&&!data.final.insufficient
 const d=future&&available?data?.final:data?.study
 const x=d?.rows[key],p=data?.plan,example=d?.examples.find(v=>v.state===state)??d?.examples[0]
 const pct=(v?:number|null)=>v==null?'—':format(v*100)+'%'
 const date=(v:number)=>new Date(v).toISOString().slice(0,10)
 const tone=(v:number)=>v>0?'h-up':v<0?'h-down':''
 const item=(label:string,value:string,color='')=><div key={label}><dt>{label}</dt><dd className={color}>{value}</dd></div>
 const heads=(cols:string[])=><thead><tr>{cols.map(v=><th key={v}>{v}</th>)}</tr></thead>
 const points=d?.chart??[],values=points.flatMap(v=>[v[key],v.hold])
 const max=Math.max(1.05,...values),min=Math.min(.95,...values)
 const y=(v:number)=>10+155*(max-v)/(max-min)
 const line=(k:string)=>['0,'+y(1),...points.map((v,i)=>((i+1)*800/points.length)+','+y(v[k]))].join(' ')
 const net=tr('สุทธิ','Net'),stress=tr('เพิ่มต้นทุน','Stress'),dev=tr('ช่วงพัฒนา','Development'),test=tr('ชุดสอบใหม่','Confirmation')
 return <main className="workspace hz meta mx-auto">
   <header className="desk-row"><ChartSpline className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 23</span>
      <a href="http://127.0.0.1:8787/">{t('Phase 24 · Market scanner')} ↗</a>
     <a href="http://127.0.0.1:8785/">{t('Phase 22 · Portfolio lab')} ↗</a>
     <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
   <div className="workspace-header flex-wrap"><div><h1>{t('Phase 23 · Adaptive allocation')}</h1>
     <p>{tr('พอร์ตจำลองย้อนหลัง · ไม่มีการส่งคำสั่ง','Historical simulation · No orders')}</p></div>
     {d&&<span className="hint">{future&&available?test:dev} · {date(d.start)} – {date(d.end)} UTC · {tr('ไม่รวมวันสิ้นสุด','exclusive end')}</span>}</div>
   {(error||data?.error)&&<p role="alert" className="gold">{tr('รายงานบางส่วนไม่พร้อม ตรวจบันทึกของบริการ','Report unavailable or stale. Check service log.')}</p>}
   {d&&x&&<>
   <section className="panel panel-pad"><div className="desk-row"><h2>{names[key]}</h2>
     <span className="ms-auto h-up">━ {names[key]}</span><span className="gold">━ {names.hold}</span></div>
     <dl className="hz-list">{item(tr('ผลสะสมสุทธิ','Cumulative net'),pct(x.net),tone(x.net))}
       {item('Max DD',pct(x.dd))}{item(tr('ลด DD เทียบซื้อถือ','DD reduction'),pct(x.relief))}
       {item(tr('รับผลบวก','Upside capture'),pct(x.upside))}{item('Sharpe',format(x.sharpe))}
       {item(tr('สัดส่วนลงทุนเฉลี่ย','Mean exposure'),pct(x.exposure))}</dl>
     <div style={{display:'grid',gridTemplateColumns:'66px minmax(0,1fr)'}}>
       <div className="hint" style={{display:'flex',flexDirection:'column',justifyContent:'space-between'}}><span>{pct(max-1)}</span><span>{pct(min-1)}</span></div>
       <svg role="img" aria-label={tr('ผลสะสมรายสัปดาห์','Weekly cumulative return')} width="100%" height="175" viewBox="0 0 800 175" preserveAspectRatio="none">
         {[max,1,min].map(v=><line key={v} x1="0" x2="800" y1={y(v)} y2={y(v)} stroke="var(--line)" strokeDasharray={v===1?'4 3':undefined}/>)}
         {['hold',key].map((k,i)=><polyline key={i} points={line(k)} fill="none" stroke={i?'var(--mint)':'#e5b550'} strokeWidth="2" vectorEffect="non-scaling-stroke"/>)}
       </svg></div>
     <div className="meta-check">{Object.entries(x.checks).map(([k,v])=><p key={k} className={v?'h-up':'gold'}>{v?'✓':'×'} {names[k]}</p>)}</div>
     <p className="desk-row hint">{tr('ผลตอบแทนรวมรายวันในวันที่ซื้อถือ 100% บวก เทียบกับผลบวกของซื้อถือในวันเดียวกัน · เส้นประ 0%','Sum of daily returns on positive full-hold days relative to that benchmark · Dashed line at 0%')}</p>
   </section>
   <section className="panel"><div className="desk-row"><h2>{tr('เลือกพอร์ตเพื่อเทียบผล','Select a portfolio')}</h2><span className="ms-auto hint">{tr('ชั่วโมงที่ขาด','Missing hours')} · {d.missing}</span></div>
    <div className="table-scroll"><table>{heads([tr('พอร์ต','Portfolio'),net,stress,'Max DD','Sharpe',tr('ยอดซื้อขาย (เท่า)','Turnover (×)'),tr('ต้นทุน / ทุนเริ่มต้น','Costs / initial capital')])}
    <tbody>{Object.entries(d.rows).map(([k,v])=><tr key={k} className={k===key?'h-selected':''} onClick={()=>pick(k)}>
     <th><button onClick={()=>pick(k)}>{names[k]}</button></th><td className={tone(v.net)}>{pct(v.net)}</td><td className={tone(v.stress)}>{pct(v.stress)}</td>
     <td>{pct(v.dd)}</td><td>{format(v.sharpe)}</td><td>{format(v.turnover,1)}</td><td>{pct(v.paid)}</td></tr>)}</tbody></table></div>
     <p className="desk-row hint">{tr('ต้นทุนรวมค่าธรรมเนียมและราคาคลาดเคลื่อน สะสมทั้งช่วง หักในผลสุทธิแล้ว','Cumulative fees and friction are included in net returns.')}</p></section>
   <div className="meta-pair"><section className="panel panel-pad"><h2>{tr('ผลตามช่วงเวลา','Walk-forward periods')}</h2>
     <div className="meta-groups">{x.periods.map((v,i)=><div key={i}><span>{date(d.boundaries[i])}</span><b className={tone(v)}>{pct(v)}</b><b className="gold">{pct(d.rows.hold.periods[i])}</b></div>)}</div>
     <p className="hint">{tr('วันเริ่ม UTC · พอร์ตที่เลือก · ซื้อถือ 100%','Start UTC · Selected · Full hold')}</p></section>
     <section className="panel panel-pad"><h2>{tr('ผลตามภาวะตลาด','Regime attribution')}</h2>
       <div className="meta-groups">{Object.entries(x.states).map(([k,v])=><div key={k}><span>{names[k]}</span><b>{format(v.hours,0)} h</b><b className={tone(v.net)}>{v.hours?pct(v.net):'—'}</b></div>)}</div>
       <p className="hint">{tr('ทบต้นเฉพาะชั่วโมงในภาวะนั้น','Compounded over hours in each state')}</p></section></div>
   {example&&<section className="panel panel-pad"><h2>{tr('ตัวอย่างเป้าหมายพอร์ตปรับเมื่อจำเป็นในอดีต','Historical adaptive targets')}</h2>
    <div className="meta-nav">{d.examples.map(e=><button key={e.state} aria-pressed={e.state===example.state} onClick={()=>choose(e.state)}>{names[e.state]}</button>)}</div>
    <dl className="hz-list">{Object.entries(example.weights).map(([s,w])=>item(s,pct(w)))}{item(names.cash,pct(example.cash))}{item(tr('ตัวคูณความผันผวน','Volatility multiplier'),pct(example.scale))}</dl>
    <p className="hint">{timestamp(example.at)} · {example.state==='crash'?tr('หยุดถือเมื่อค่ามัธยฐานของผลตอบแทน 3 เหรียญร่วงแรง รวมช่วงพัก 24 ชั่วโมง','Median return shock or 24-hour cooldown'):example.state==='unknown'?tr('รอแท่งปิดครบ','Waiting for closed bars'):tr('จำนวนเหรียญที่ขึ้น / ลง','Up / down votes')+' '+example.up+' / '+example.down} · {tr('เป้าก่อนใช้เกณฑ์ปรับพอร์ต','Before turnover bands')}</p></section>}
   <div className="meta-pair"><section className="panel panel-pad"><h2>Monte Carlo · 10,000</h2>
     <dl className="hz-list">{item(tr('สัดส่วนขาดทุน','Loss frequency'),pct(x.mc?.loss))}{item(tr('ชนะซื้อถือ','Beat hold'),pct(x.mc?.beat))}
       {item('P5 – P95',pct(x.mc?.p5)+' – '+pct(x.mc?.p95))}</dl>
     <p className="hint">{tr('สุ่มสัปดาห์จริงเป็นคู่ ผลในอดีตไม่รับประกันกำไร','Matched historical weeks. Past performance cannot guarantee profits.')}</p></section>
     <section className="panel panel-pad"><h2>{test}</h2>
       {p&&<dl className="hz-list">{item(tr('เริ่มทดสอบ','Start'),timestamp(p.start))}{item(tr('สรุปหลัง','Release after'),timestamp(p.release))}</dl>}
       {available?<div className="meta-nav"><button aria-pressed={!future} onClick={()=>show(false)}>{dev}</button><button aria-pressed={future} onClick={()=>show(true)}>{test}</button></div>
        :<p className="gold">{data?.final?.insufficient?tr('ข้อมูลไม่ครบ','Insufficient data'):tr('รอข้อมูลใหม่ ไม่ใช้ผลระหว่างทาง','Awaiting new data. No interim results.')}</p>}
     </section></div></>}
 </main>
}
