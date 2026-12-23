import {useEffect,useState} from 'react'
import {Radar} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Quote={s:string;at:number;depthAt:number;score:number;bid:number;ask:number;skew:number;spread:number;move:number;volume:number}
type Study={start:number;held:boolean;method:string;n:number;assets:number;net:number|null;stress:number|null;win:number|null}
type Data={catalog:{symbols?:string[];eligible:number;spot:number};saved:number|null;rows:Quote[]
 study?:{rows:Study[];days:number;seconds:number};audit?:Record<string,{days:number;missing:number;rejected:number}>}

export default function Scanner24(){
 const {language,setLanguage,t,format,timestamp}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Data>()
 const [now,clock]=useState(Date.now())
 const [failed,fail]=useState(false)
 const [filter,search]=useState('')
 useEffect(()=>{
   let active=true,timer=0
   const controller=new AbortController()
   async function poll(){
     try{
       const r=await fetch('/api/scanner',{cache:'no-store',signal:controller.signal})
       if(!r.ok)throw Error()
       const v=await r.json()
       if(active){set(v);fail(false);clock(Date.now())}
     }catch{if(active)fail(true)}
     if(active)timer=window.setTimeout(poll,1000)
   }
   const tick=setInterval(()=>clock(Date.now()),250)
   void poll()
   return ()=>{active=false;controller.abort();clearTimeout(timer);clearInterval(tick)}
 },[])
 const symbols=data?.catalog.symbols??[]
 const rows=failed?[]:data?.rows.filter(x=>now>=x.at&&now-x.at<=5000&&now>=x.depthAt&&now-x.depthAt<=2500)??[]
 const missing=symbols.filter(s=>!rows.some(x=>x.s===s))
 const pct=(v:number|null)=>v==null?'—':format(100*v)+'%'
 const price=(v:number)=>v.toLocaleString('en-US',{maximumFractionDigits:12})
 const heads=(a:string[])=><thead><tr>{a.map(s=><th key={s}>{s}</th>)}</tr></thead>
 const unavailable=tr('ไม่พร้อม','Unavailable')
 const methods:Record<string,string>={model:tr('โมเดล','Model'),momentum:tr('แรงส่ง','Momentum'),all:tr('ทุกสัญญาณ','All eligible')}
 return <main className="workspace hz meta mx-auto">
   <header className="desk-row flex-wrap"><Radar className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 24</span>
   <a href="http://127.0.0.1:8788/">{t('Phase 25 · Strategy tests')} ↗</a>
   <a href="http://127.0.0.1:8786/">Phase 23 ↗</a>
   <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
   <div className="workspace-header flex-wrap"><div><h1>{t('Phase 24 · Market scanner')}</h1>
    <p>Binance Spot · USDT · {tr('วิจัยเท่านั้น ไม่มีการส่งคำสั่ง','Research only · No orders')}</p></div>
    <strong className={rows.length?'h-up':'gold'}>{tr('ข้อมูลสด','Live')} {rows.length} / {symbols.length}</strong></div>
   <section className="panel panel-pad">
    <div className="desk-row flex-wrap"><h2>{tr('อันดับตลาดสด','Live ranking')}</h2>
    <span className="hint">Spot {data?.catalog.spot??'—'} · {tr('ผ่านเกณฑ์','Eligible')} {data?.catalog.eligible??'—'}</span>
    <input className="ms-auto border rounded px-2 py-1 max-w-full" aria-label={tr('ค้นหาคู่','Find pair')} placeholder={tr('ค้นหาคู่','Find pair')} value={filter} onChange={e=>search(e.target.value)}/></div>
    <p className="hint">{tr('คะแนนมาจากแรงซื้อในสมุด 45 ส่วนต่างแคบ 25 ปริมาณซื้อขาย 15 และแรงส่ง 15 คะแนนสูงไม่ได้บอกโอกาสชนะ','Score weights are bid imbalance 45, tight spread 25, turnover 15 and momentum 15. Scores do not estimate win probability.')}</p>
    {rows.length>0?<div className="table-scroll"><table>{heads([tr('คู่','Pair'),tr('คะแนน','Score'),'Bid','Ask','24h','Spread (bp)',tr('แรงซื้อสุทธิ','Imbalance'),'24h M USDT',tr('เวลาเหตุการณ์','Event time')])}
     <tbody>{rows.filter(x=>x.s.includes(filter.trim().toUpperCase())).map(x=><tr key={x.s}>
      <td>{x.s}</td><td className="gold">{x.score}</td><td>{price(x.bid)}</td><td>{price(x.ask)}</td>
      <td className={x.move>=0?'h-up':'h-down'}>{format(x.move)}%</td><td>{format(x.spread)}</td>
      <td className={x.skew>=0?'h-up':'h-down'}>{pct(x.skew)}</td><td>{format(x.volume/1e6)}</td><td>{timestamp(x.at)}</td>
     </tr>)}</tbody></table></div>:<p className="gold">{unavailable}</p>}
    {missing.length>0&&<p className="hint">{unavailable} · {missing.join(', ')}</p>}
    <p className="hint">{tr('บันทึกสมุด 10 ระดับล่าสุด','Last top-10 sample')} · {data?.saved&&now-data.saved<90000&&!failed?timestamp(data.saved):unavailable}</p>
   </section>
   <section className="panel panel-pad"><h2>{tr('ทดสอบย้อนหลังรายวัน','Daily historical evaluation')} · 2021-01-01 – 2024-08-30 UTC</h2>
    <p>{tr('ผลเฉลี่ยต่อสัญญาณหลังหักต้นทุน ทดสอบทีละปีถึง ส.ค. 2024 แยก 8 คู่ที่ไม่ได้ใช้ฝึก ระวังจำนวนตัวอย่างน้อยและอคติจากการเลือกคู่','Mean per signal after costs, yearly through Aug 2024. Eight pairs excluded from fitting. Small samples and panel selection can bias results.')}</p>
    {data?.study?.rows.length?<div className="table-scroll"><table>{heads([tr('ปี','Year'),tr('กลุ่ม','Group'),tr('วิธี','Method'),tr('คู่','Pairs'),'N',tr('ชนะ','Win'),tr('สุทธิ 30 bp','Net 30 bp'),tr('สุทธิ 60 bp','Net 60 bp')])}
     <tbody>{data.study.rows.map(x=><tr key={[x.start,x.held,x.method].join()}><td>{new Date(x.start).getUTCFullYear()}</td>
      <td>{x.held?tr('คู่ใหม่','Unseen'):tr('คู่เดิม','Seen')}</td><td>{methods[x.method]}</td><td>{x.assets}</td>
      <td className={x.n<30?'gold':''}>{x.n}</td><td>{pct(x.win)}</td><td>{pct(x.net)}</td><td>{pct(x.stress)}</td></tr>)}</tbody></table></div>:unavailable}
    <details><summary>{tr('คุณภาพข้อมูลรายวัน','Daily coverage')} · {data?.study?.days??'—'}</summary>
     <p>LUNAUSDT · {tr('ตัดออกจากโมเดล','Excluded from model')}</p>
     <div className="table-scroll"><table>{heads([tr('คู่','Pair'),tr('วัน','Days'),tr('ขาด','Missing'),tr('ไม่ผ่าน','Rejected')])}
     <tbody>{Object.entries(data?.audit??{}).map(([s,x])=><tr key={s}><td>{s}</td><td>{x.days}</td><td>{x.missing}</td><td>{x.rejected}</td></tr>)}</tbody></table></div>
    </details>
   </section>
 </main>
}
