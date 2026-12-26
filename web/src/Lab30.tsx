import {useEffect,useState} from 'react'
import {Activity} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Balance={cash:number;units:number;cost:number;fees:number;fills:number}
type Plan={action?:string;target?:number;delta?:number;price?:number;original:number;checked:number;votes:number;regime:string;vol:number;bar:number;reason:string;crash:boolean}
type Point={at:number;values:Record<string,number>}
type Report={last:number|null;coverage:number;rows:Record<string,{net:number|null;cost:number;dd:number|null;fills:number}>}
type Lab={started:number;slot:number;paused:boolean;failed:boolean;quote?:{bid:number;ask:number;event:number}
 book:Record<string,Balance>;plans:Record<string,Plan>;journal:(Plan&Balance&{account:string;at:number;slot:number})[]
 summary?:{stats:Report&{curve:Point[]};reports:Record<number,Report>}}
const colors=['#66e6c2','#74baff','#f9c45b','#eb91ec','#ff897b','#b1ccfe']
const day=86400000

export default function Lab30(){
 const {language,setLanguage,t,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [d,set]=useState<Lab>(),[mode,choose]=useState('strict'),[offset,page]=useState(0)
 const [period,show]=useState(0),[reload,refresh]=useState(0),[error,fail]=useState(false)
 useEffect(()=>{
  const c=new AbortController()
  let id=0
  async function load(){
   try{
    const r=await fetch('/api/lab?offset='+offset,{signal:c.signal,cache:'no-store'})
    if(!r.ok)throw Error()
    const x=await r.json()
    if(!c.signal.aborted){set(x);fail(false)}
   }catch{if(!c.signal.aborted){fail(true);set(undefined)}}
   if(!c.signal.aborted)id=window.setTimeout(load,2000)
  }
  void load()
  return ()=>{c.abort();clearTimeout(id)}
 },[offset,reload])
 const unavailable=tr('ข้อมูลไม่พร้อมใช้งาน','Unavailable')
 if(!d)return <main className="workspace">{error?unavailable:'…'}</main>
 const q=d.quote, stats=d.summary?.stats, curve=stats?.curve??[]
 const keys=Object.keys(d.book).filter(k=>k.startsWith(mode+'.'))
 const names=[tr('ซื้อแล้วถือ','Buy & hold'),'SMA 200',tr('ยืนยันสองสัปดาห์','Two-week confirmation'),tr('ปรับตามตลาด','Dynamic exposure'),tr('ทยอยปรับ','Staged exposure'),tr('เสียงข้างมาก','Majority vote')]
 const reasons=[tr('ซื้อครั้งเดียวแล้วถือ','Enter once and hold'),tr('ถือเมื่อปิดเหนือ SMA 200','Hold above SMA 200'),tr('เริ่มเมื่อได้เสียงข้างมากสองสัปดาห์ติด','Enter after two weekly majorities'),tr('ใช้แนวโน้มและความผันผวน','Trend and volatility tiers'),tr('ปรับครั้งละไม่เกิน 25 จุดเปอร์เซ็นต์ ยกเว้นออกฉุกเฉิน','Move up to 25 pp except crash exits'),tr('เหนือ SMA อย่างน้อย 2 จาก 50/100/200','Above two of SMA 50/100/200')]
 const why:Record<string,string>={expired:tr('พ้นเวลา','Missed window'),paused:tr('พักอยู่','Paused'),depth:tr('ปริมาณที่ราคาแรกไม่พอ','Insufficient depth'),changed:tr('สัญญาณเปลี่ยน','Signal changed'),rule:tr('ตามกฎ','Rule')}
 const pct=(v?:number|null)=>v==null?'—':f(100*v)+'%'
 const heads=(a:string[])=><thead><tr>{a.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const report=period?d.summary?.reports[period]:stats
 const value=(p:Point,k:string)=>p.values[k]/100-100
 const values=curve.flatMap(p=>keys.map(k=>value(p,k)))
 const high=Math.max(.01,...values),low=Math.min(-.01,...values)
 const y=(v:number)=>12+144*(high-v)/(high-low)
 const x=(p:Point)=>5+890*(p.at-curve[0].at)/Math.max(1,curve[curve.length-1].at-curve[0].at)
 async function toggle(){
  if(!confirm(d?.paused?tr('เริ่มการทดลองทั้ง 12 พอร์ตต่อหรือไม่','Resume all 12 accounts?'):tr('พักทั้ง 12 พอร์ตหรือไม่ รอบที่ถึงกำหนดระหว่างพักจะถูกข้าม','Pause all 12 accounts? Slots due while paused will be skipped.')))return
  try{
   const r=await fetch('/api/pause?paused='+!d?.paused,{method:'POST',headers:{'X-Lab':'30'}})
   if(!r.ok)throw Error()
   refresh(i=>i+1)
  }catch{alert(unavailable)}
 }
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><Activity className="h-up"/><strong>PAPER DESK</strong><span className="tag">BTC / USDT · 30</span>
 <a href="http://127.0.0.1:8791/">{t('Phase 28 · Research center')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{t('Phase 30 · Live paper lab')}</h1>
 <p>{tr('วิจัยเท่านั้น · 12 พอร์ตจำลอง พอร์ตละ 10,000 USDT','Research only · 12 virtual accounts of 10,000 USDT each')} · {time(d.started)}</p></div>
 <button className="tag" onClick={toggle}>{d.paused?tr('เริ่มต่อ','Resume'):tr('พักทั้ง 12 พอร์ต','Pause all 12')}</button></div>
 <section className="panel panel-pad">
 <div className="desk-row"><strong className={q?'h-up':'h-down'}>Binance Spot · {q?'BTCUSDT':unavailable}</strong>
 {q&&<>Bid {f(q.bid)} · Ask {f(q.ask)} <span className="hint">{time(q.event)}</span></>}
 <span className="ms-auto">{tr('รอบถัดไป','Next slot')} · {time(d.slot)}</span></div>
 {(d.paused||d.failed)&&<p className="h-down">{d.paused?tr('พักการเทรด รอบที่พลาดจะถูกข้าม','Paused. Missed slots are skipped.'):unavailable}</p>}
 <div className="desk-row">{['strict','flex'].map((m,i)=><button key={m} aria-pressed={mode===m} className={'rounded-md border px-4 py-2 '+(mode===m?'bg-teal-950 text-teal-200':'border-slate-700')} onClick={()=>choose(m)}>{i?'Flexible':'Strict'}</button>)}
 <span>{mode==='strict'?tr('จันทร์ 07:00–07:05 น. ไทยเท่านั้น','Mon 07:00–07:05 Bangkok only'):tr('ถ้าพลาด ตรวจซ้ำก่อนอังคาร 07:00 น. ไทย','If late, recheck before Tue 07:00 Bangkok')}</span></div>
 <p className="hint">{tr('แผนตัวอย่างจากแท่งปิดและราคาสด จะคำนวณใหม่เมื่อถึงรอบ · ไม่มีการซื้อย้อนหลัง','Indicative plans using closed bars and live quotes. Recomputed at the slot. No backfills.')}</p>
 </section>
 <div className="hz-grid">{keys.map((k,i)=>{
 const a=d.book[k],p=d.plans[k],equity=q?a.cash+a.units*q.bid:null,w=p?.target??p?.original
 return <section className="panel panel-pad" key={k}>
 <div className="desk-row"><strong style={{color:colors[i]}}>{'ABCDEF'[i]} · {names[i]}</strong><b className="ms-auto">{p?.action??'—'}</b></div>
 <p>{reasons[i]}</p>
 <dl className="hz-list">{[
 [tr('มูลค่า USDT','Equity USDT'),f(equity)],[tr('กำไรสุทธิ','Net P&L'),equity==null?'—':f(equity-10000)],
 ['BTC',f(a.units,8)],[tr('เงินสด','Cash'),f(a.cash)],[tr('ต้นทุนรวม','Total costs'),f(a.cost)],
 [tr('เป้า BTC / เงินสด','Target BTC / cash'),w==null?'—':pct(w)+' / '+pct(1-w)],
 [tr('ปรับ BTC','BTC change'),f(p?.delta,8)],[tr('ราคาประมาณ','Est. fill'),f(p?.price)]
 ].map(([label,v])=><div key={label}><dt>{label}</dt><dd>{v}</dd></div>)}</dl>
 <p className="hint">{p?<>{time(p.bar+day)} · SMA {p.votes}/3 · {p.regime} · σ {pct(p.vol)} {p.crash?'⚠':''} {why[p.reason]}</>:unavailable}</p>
 </section>})}</div>
 <section className="panel panel-pad"><h2>{tr('ผลตอบแทนสะสม','Cumulative returns')} (%) · {mode}</h2>
 {curve.length>0?<><div className="desk-row">{names.map((n,i)=><span key={n} style={{color:colors[i]}}>{n}</span>)}</div>
 <div className="flex gap-3"><div className="flex flex-col justify-between"><small>{f(high)}</small><small>{f(low)}</small></div>
 <svg className="w-full min-w-0" height="170" viewBox="0 0 900 170" preserveAspectRatio="none" role="img" aria-label={tr('กราฟผลตอบแทน','Return chart')}>
 <path d={'M5 '+y(0)+' H895'} stroke="#536478" strokeDasharray="5 5"/>
 {keys.map((k,i)=><g key={k}><path fill="none" stroke={colors[i]} strokeWidth="2" vectorEffect="non-scaling-stroke" d={curve.map((p,j)=>(j?'L':'M')+x(p)+' '+y(value(p,k))).join(' ')}/>
 <circle r="3" fill={colors[i]} cx={x(curve[curve.length-1])} cy={y(value(curve[curve.length-1],k))}/></g>)}</svg></div>
 <div className="flex justify-between hint"><span>{time(curve[0].at)}</span><span>{time(curve[curve.length-1].at)}</span></div></>:<p>{unavailable}</p>}
 <div className="desk-row">{[0,7,30,60,90].map(n=><button key={n} className={period===n?'h-up':''} onClick={()=>show(n)}>{n?n+tr(' วัน',' days'):tr('ล่าสุด','Latest')}</button>)}</div>
 {report?<><p>{tr('ความครอบคลุมรายนาที','Minute coverage')} {pct(report.coverage)} · {report.last?time(report.last):unavailable}</p>
 <div className="table-scroll"><table>{heads([tr('พอร์ต','Account'),tr('กำไรสุทธิ','Net USDT'),'%','Max DD',tr('ต้นทุน','Costs'),tr('เทรด','Fills')])}<tbody>
 {keys.map((k,i)=>{const r=report.rows[k];return <tr key={k}><td>{names[i]}</td><td>{f(r.net)}</td><td>{r.net==null?'—':pct(r.net/10000)}</td><td>{pct(r.dd)}</td><td>{f(r.cost)}</td><td>{r.fills}</td></tr>})}
 </tbody></table></div></>:<p>{period?time(d.started+period*day):unavailable}</p>}</section>
 <section className="panel panel-pad"><h2>{tr('ประวัติการตัดสินใจทั้งสองโหมด','Decision log · both modes')}</h2>
 <div className="table-scroll"><table>{heads([tr('รอบ','Slot'),tr('บันทึก','Logged'),tr('พอร์ต','Account'),tr('ผล','Action'),'BTC Δ',tr('ราคา','Price'),tr('เหตุผล','Reason')])}
 <tbody>{d.journal.map(r=><tr key={r.slot+r.account}><td>{time(r.slot)}</td><td>{time(r.at)}</td><td>{r.account}</td><td>{r.action}</td><td>{r.action==='SKIP'?'—':f(r.delta,8)}</td><td>{r.action==='SKIP'?'—':f(r.price)}</td><td>{why[r.reason]}</td></tr>)}</tbody></table></div>
 {!d.journal.length&&<p>{tr('ยังไม่มีบันทึก','No decisions yet')}</p>}
 <div className="desk-row"><button disabled={!offset} onClick={()=>page(offset-24)}>← {tr('ใหม่กว่า','Newer')}</button><button disabled={d.journal.length<24} onClick={()=>page(offset+24)}>{tr('เก่ากว่า','Older')} →</button></div></section>
 </main>
}
