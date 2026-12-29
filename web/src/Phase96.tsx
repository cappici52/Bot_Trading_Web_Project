import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Attribution={signals:number;count:number;wins:number;pnl:number;cost:number}
type Score={net:number;stress:number;buys:number;dd:number;stressDD:number;blocked:{overlap:number;cash:number};
 states:Record<string,Attribution>;stressStates:Record<string,Attribution>}
type Panel={start:number;end:number;scores:Record<string,Score>}
type Report={at:number;panels:Record<string,Panel>;normalCI:number[];stressCI:number[];
 plan:{routes:Record<string,string|null>;prior:{capital:number;fee:number;slippage:number}}}
const date=(ms:number)=>new Date(ms).toISOString().slice(0,10)
const title=(x:Panel)=>date(x.start)+' – '+date(x.end-1)
const baseline='75-full'

export default function Phase96(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>(),[index,pick]=useState(0),[stress,toggle]=useState(false)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study96.json',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(set).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const labels:Record<string,string>={
  router:tr('สลับกลยุทธ์','Regime routing'),'75-full':tr('75 · ครบทุกกรอบ','75 · All frames'),
  '73-stop5':tr('73 · สวิง SL 5%','73 · Swing 5% stop'),'89-stronger':tr('89 · แข็งแรงกว่า BTC','89 · Stronger than BTC'),
  strong:tr('ขึ้นแรง ≥ 3%','Strong ≥ 3%'),up:tr('ขึ้น 1% ถึงต่ำกว่า 3%','Up 1% to <3%'),
  range:tr('ในกรอบ −1% ถึง 1% ไม่รวมขอบ','Range strictly between −1% and 1%'),
  down:tr('ลง ≤ −1%','Down ≤ −1%'),volatile:tr('ผันผวน ≥ 1%','Volatile ≥ 1%')}
 const pct=(v:number)=>f(v*100,2)+'%'
 const color=(v:number,s:string)=><span className={v>0?'h-up':v<0?'h-down':''}>{v>0?'+':''}{s}</span>
 const gain=(v:number)=>color(v,pct(v))
 const head=(cells:string[])=><thead><tr>{cells.map(h=><th key={h}>{h}</th>)}</tr></thead>
 const header=<header className="desk-row flex-wrap"><strong>PAPER DESK</strong><span className="tag">96 · {tr('ย้อนหลังเท่านั้น','Replay only')}</span>
  <a href={routes[97]}>{tr('ทดสอบตลาดต่างช่วง','Earlier tests')} ↗</a>
  <a href={routes[95]}>{tr('เทียบกลยุทธ์','Strategy comparison')} ↗</a><a href={routes[92]}>{tr('แผนวันนี้','Daily plans')} ↗</a>
  <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 if(!data)return <main className="workspace hz meta mx-auto">{header}<p>{data===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p></main>
 const panels=Object.values(data.panels).sort((a,b)=>a.start-b.start)
 const panel=panels[index],r=panel.scores.router
 const ci=stress?data.stressCI:data.normalCI
 const prior=data.plan.prior,scale=stress?2:1
 const field=stress?'stress':'net',dd=stress?'stressDD':'dd'
 const count=(check:(x:Score,y:Score)=>boolean)=>panels.filter(p=>check(p.scores.router,p.scores[baseline])).length
 return <main className="workspace hz meta mx-auto">
  {header}
  <div className="workspace-header flex-wrap gap-3">
   <div><h1>{tr('สลับกลยุทธ์ตามตลาด','Market regime routing')}</h1>
    <p className="hint">{time(data.at)} · {tr('ทุนเริ่มต้นต่อช่วง','Initial capital per window')} {f(prior.capital,0)} USDT</p>
   </div>
   <div className="meta-nav">{[false,true].map(v=><button key={String(v)} aria-pressed={v===stress} onClick={()=>toggle(v)}>{v?tr('ต้นทุน ×2','2× costs'):tr('ต้นทุนปกติ','Normal costs')}</button>)}</div>
  </div>
  <div className="grid gap-3 my-4 sm:grid-cols-3">
   {[[tr('ผลบวกหลังต้นทุน','Positive after costs'),count(x=>x[field]>0)],
     [tr('ชนะ Phase 75','Beat Phase 75'),count((x,y)=>x[field]>y[field])],
     [tr('ขาดทุนจากจุดสูงสุดน้อยกว่า Phase 75','Lower drawdown than Phase 75'),count((x,y)=>x[dd]<y[dd])]].map(([k,n])=>
     <div key={k} className="panel panel-pad"><p className="hint">{k}</p><strong className="text-xl">{n} / {panels.length}</strong></div>)}
  </div>
  <section className="panel panel-pad">
   <h2>{tr('สลับกลยุทธ์เทียบกับใช้ Phase 75 อย่างเดียว','Routing versus Phase 75 alone')}</h2>
   <p className="hint">{tr('ค่าธรรมเนียม','Fee')} {pct(prior.fee*scale)} · {tr('ราคาคลาดเคลื่อนต่อขา','Slippage per side')} {pct(prior.slippage*scale)} · {tr('กดช่วงเวลาเพื่อดูที่มาของผล','Select a window for attribution')}</p>
   <div className="table-scroll"><table>
    {head(['UTC',tr('สลับ','Router'),'P75',tr('ส่วนต่าง (จุดเปอร์เซ็นต์)','Edge (pp)'),tr('ลดลงสูงสุด','Router DD'),'P75 DD','P73','P89'])}
    <tbody>{panels.map((p,i)=>{
     const s=p.scores,a=s.router,b=s[baseline],delta=a[field]-b[field]
     return <tr key={p.start} className={i===index?'bg-teal-400/10':''}>
      <td><button aria-pressed={i===index} className={i===index?'h-up':'underline'} onClick={()=>pick(i)}>{index===i?'✓ ':''}{title(p)}</button></td>
      <td>{gain(a[field])}</td><td>{gain(b[field])}</td><td>{color(delta,f(100*delta,2))}</td>
      <td>{pct(a[dd])}</td><td>{pct(b[dd])}</td><td>{gain(s['73-stop5'][field])}</td><td>{gain(s['89-stronger'][field])}</td>
     </tr>
    })}</tbody>
   </table></div>
   <p className="hint mt-3">{tr('ช่วงความเชื่อมั่น 95% ของส่วนต่างผลตอบแทนลอการิทึมเฉลี่ยต่อวัน','95% interval for mean daily log return difference')} · {f(ci[0],2)} {tr('ถึง','to')} {f(ci[1],2)} bp</p>
   <p className="gold">{ci[0]<=0&&ci[1]>=0&&tr('ช่วงคร่อมศูนย์ ยังสรุปไม่ได้ว่าการสลับดีกว่า Phase 75 อย่างสม่ำเสมอ · ','The interval spans zero. A consistent improvement is unproven. ')}{tr('เป็นข้อมูลที่เคยใช้วิจัย ยังไม่เปลี่ยนแผนสด','Previously studied data. Daily plans unchanged.')}</p>
  </section>
  <section className="panel panel-pad mt-4">
   <h2>{tr('ผลตามสภาพตลาดตอนเข้า','Results by entry regime')} · {title(panel)}</h2>
   <p>{tr('กำไรสุทธิ','Net P&L')} {color(r[field],f(prior.capital*r[field],2))} USDT · {tr('เปิด','Opened')} {r.buys} · {tr('ข้ามเพราะถืออยู่','Already held')} {r.blocked.overlap} · {tr('เงินไม่พอ','Insufficient cash')} {r.blocked.cash}</p>
   <div className="table-scroll"><table>
    {head([tr('BTC 24 ชั่วโมง','BTC 24h'),tr('วิธี','Method'),tr('สัญญาณ','Signals'),tr('เปิด','Opened'),tr('กำไร (ครั้ง)','Wins'),tr('ต้นทุน','Cost'),tr('สุทธิ USDT','Net USDT')])}
    <tbody>{Object.entries(data.plan.routes).map(([k,rule])=>{
     const v=(stress?r.stressStates:r.states)[k]
     return <tr key={k}><td>{labels[k]}</td><td>{rule?labels[rule]:tr('งดเปิดใหม่','No new entries')}</td>
      <td>{v.signals}</td><td>{v.count}</td><td>{v.wins}</td><td>{f(v.cost)}</td><td>{color(v.pnl,f(v.pnl))}</td></tr>
    })}</tbody>
   </table></div>
   <p className="hint mt-3">{tr('ดูความผันผวนของผลตอบแทนรายชั่วโมงก่อนทิศทาง ใช้ 24 ชั่วโมงที่ปิดแล้วและเว้นอย่างน้อย 1 นาที กฎมีผลกับการเปิดใหม่เท่านั้น แต่ละเหรียญถือได้ครั้งละหนึ่งสถานะ ใช้เงินสดร่วมกัน','Volatility takes priority over direction. Uses 24 closed hourly returns with at least a one-minute delay. Only new entries switch. One position per asset, shared cash.')}</p>
   <p className="hint">{tr('DD วัดจากยอดสิ้นวัน สุ่มซ้ำช่วงละ 14 วันแบบจับคู่ 5,000 ครั้ง ไม่ข้ามรอบทุน 1 bp เท่ากับ 0.01% · Phase 89 ไม่มีการยืนยันจากข่าวและความลึกตลาดสด','Daily closing drawdown. 5,000 paired 14-day block resamples within each window. 1 bp equals 0.01%. Phase 89 lacks live news and depth confirmation.')}</p>
  </section>
 </main>
}
