import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Headline={source:string;title:string;url:string;kind:string;tag:string;published:number;seen:number}
type WindowResult={status:string;event?:{change:number;adverse:number;amplitude:number};control?:{amplitude:number}}
type News={
 feeds:Record<string,{state:string;checked?:number;due?:number;ok?:number}>
 counts:Record<string,number>;events:Headline[];recent:number;at:number
 trials:{seen:number;markets:Record<string,Record<string,WindowResult>>}[]
 summary:Record<string,{n:number;extraRange:number|null;extraLoss:number|null}>
}

export default function News34(){
 const {language,setLanguage,timestamp:time,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [news,set]=useState<News>(),[error,fail]=useState(false)
 const [source,filter]=useState(''),[tag,group]=useState(''),[symbol,pick]=useState('BTCUSDT')
 useEffect(()=>{
  const c=new AbortController()
  let id=0
  async function refresh(){
   try{
    const r=await fetch('/api/news34',{signal:c.signal,cache:'no-store'})
    if(!r.ok)throw Error()
    const data=await r.json()
    if(!c.signal.aborted){set(data);fail(false)}
   }catch{if(!c.signal.aborted){set(undefined);fail(true)}}
   if(!c.signal.aborted)id=window.setTimeout(refresh,31000)
  }
  void refresh()
  return ()=>{c.abort();clearTimeout(id)}
 },[])
 const names:Record<string,string>={
  ok:tr('รับข้อมูลได้','Available'),unavailable:tr('ไม่พร้อม','Unavailable'),cooldown:tr('รอรอบใหม่','Cooldown'),
  blocked:tr('ผู้ให้บริการจำกัดสิทธิ์','Access restricted'),stale:tr('ข้อมูลล่าช้า','Stale'),
  initial:tr('ข้อมูลตั้งต้น','Initial archive'),late:tr('รับช้า','Late'),new:tr('รับทันเวลา','Timely'),
  policy:tr('นโยบายการเงิน','Monetary policy'),economy:tr('เศรษฐกิจ','Economy'),security:tr('ความปลอดภัย','Security'),
  rules:tr('กำกับดูแล','Regulation'),upgrade:tr('อัปเกรดเครือข่าย','Network upgrade'),other:tr('อื่น ๆ','Other'),
  pending:tr('รอครบเวลา','Pending'),gap:tr('ราคาไม่ครบ','Missing prices'),single:tr('ไม่มีวันเทียบ','No comparison'),paired:tr('ครบทั้งสองวัน','Paired')}
 const pct=(v?:number|null)=>v==null?'—':f(v*100,3)+'%'
 const list=news?.events.filter(e=>(!source||e.source===source)&&(!tag||tag===e.tag))??[]
 const stats=news?.summary[symbol]
 const heads=(a:string[])=><thead><tr>{a.map(s=><th key={s}>{s}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">NEWS · 34</span>
 <a href="/">← {tr('ศูนย์วิจัย','Research center')}</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>Phase 34 · {tr('ข่าวและปฏิกิริยาตลาด','News and market reactions')}</h1>
 <p>{tr('ข่าวทางการผ่าน RSS · ตรวจทุก 30 นาทีหรือนานกว่านั้น · ไม่มีคำสั่งซื้อขาย','Official RSS · Checks at least 30 minutes apart · No orders')}</p></div>
 <span className="hint">{news&&time(news.at)}</span></div>
 {!news?<p>{error?names.unavailable:'…'}</p>:<>
 <div className="hz-grid">{Object.entries(news.feeds).map(([s,v])=><section key={s} className="panel panel-pad">
 <div className="desk-row"><h2>{s}</h2><span className={'ms-auto '+(v.state==='ok'?'h-up':'gold')}>{names[v.state]}</span></div>
 <p>{tr('รับสำเร็จล่าสุด','Last success')} · {v.ok?time(v.ok):'—'}</p>
 <p className="hint">{tr('ตรวจครั้งถัดไป','Next check')} · {v.due?time(v.due):'—'}</p>
 </section>)}</div>
 <section className="panel panel-pad">
 <h2>{tr('ผลหลังเครื่องรับข่าว · 90 วันล่าสุด','After local receipt · Last 90 days')}</h2>
 <p>{tr('ข่าวที่รับทันเวลาในชั่วโมงล่าสุด','Timely headlines received in last hour')} {news.recent} · {tr('เหตุการณ์ที่แยกช่วงแล้ว','Separated events')} {news.trials.length}</p>
 <div className="desk-row">{Object.keys(news.summary).map(k=><button className={'border rounded-md px-3 py-2 '+(k===symbol?'h-up bg-teal-950':'border-slate-700')} key={k} aria-pressed={k===symbol} onClick={()=>pick(k)}>{k}</button>)}</div>
 {stats&&stats.n>0?<p>{tr('คู่เปรียบเทียบ 1 ชั่วโมง','One-hour pairs')} {stats.n} · {tr('ผลต่างช่วงแกว่งเฉลี่ย','Mean range difference')} {pct(stats.extraRange)} · {tr('ผลต่างจุดต่ำสุดเทียบราคาเปิด','Difference in low relative to open')} {pct(stats.extraLoss)}</p>:
 <p className="gold">{tr('ข้อมูลยังไม่พอเปรียบเทียบผลหลังข่าวกับวันก่อน','Insufficient evidence to compare with the previous day')}</p>}
 {news.trials.length>0&&<div className="table-scroll" style={{maxHeight:320}}><table>{heads([tr('รับข่าว','Received'),tr('นาที','Minutes'),tr('ผลตอบแทน','Return'),tr('ช่วงแกว่ง','Range'),tr('ช่วงแกว่งวันก่อน','Prior day range'),tr('สถานะ','Status')])}
 <tbody>{news.trials.map(e=>Object.entries(e.markets[symbol]).map(([n,w])=><tr key={e.seen+'-'+n}><td>{time(e.seen)}</td><td>{n}</td><td>{pct(w.event?.change)}</td><td>{pct(w.event?.amplitude)}</td><td>{pct(w.control?.amplitude)}</td><td>{names[w.status]}</td></tr>))}</tbody></table></div>}
 <p className="hint">{tr('เริ่มแท่งเต็มนาทีถัดจากเวลารับ รวมข่าวห่างกันไม่ถึง 4 ชั่วโมง ตัดข้อมูลตั้งต้นและข่าวรับช้าเกิน 1 ชั่วโมง ผลร่วมเวลาไม่ยืนยันสาเหตุหรือทิศทางราคา','Starts at the next full minute. Groups overlapping four-hour windows. Excludes initial items and delays over one hour. Association does not establish cause or predict direction.')}</p>
 </section>
 <section className="panel panel-pad"><h2>{tr('พาดหัวต้นฉบับ','Original headlines')}</h2>
 <div className="desk-row">{['new','late','initial'].map(k=><span key={k}>{names[k]} · {news.counts[k]??0}</span>)}</div>
 <div className="desk-row">
 <select className="bg-slate-900 p-2" aria-label={tr('แหล่งข่าว','Source')} value={source} onChange={e=>filter(e.target.value)}><option value="">{tr('ทุกแหล่ง','All sources')}</option>{Object.keys(news.feeds).map(s=><option key={s}>{s}</option>)}</select>
 <select className="bg-slate-900 p-2" aria-label={tr('หมวด','Topic')} value={tag} onChange={e=>group(e.target.value)}><option value="">{tr('ทุกหมวด','All topics')}</option>{['policy','economy','rules','security','upgrade','other'].map(k=><option value={k} key={k}>{names[k]}</option>)}</select>
 <span className="hint">{tr('จำแนกด้วยคำสำคัญ · แสดงล่าสุดไม่เกิน 20 รายการต่อแหล่ง','Keyword tags · Latest 20 items per source')}</span></div>
 {!list.length&&<p>{tr('ไม่มีหัวข้อที่ตรงกัน','No matching headlines')}</p>}
 {list.map(e=><article key={e.url} className="border-t border-slate-800 py-4">
 <div className="flex flex-wrap gap-3 mb-2"><b>{e.source}</b><span>{names[e.tag]}</span><span className="hint">{names[e.kind]}</span></div>
 <a href={e.url} className="h-up break-words" target="_blank" rel="noreferrer">{e.title} ↗</a>
 <p className="hint">{tr('เผยแพร่','Published')} {time(e.published)} · {tr('เครื่องพบครั้งแรก','First seen')} {time(e.seen)}</p>
 </article>)}</section></>}
 </main>
}
