import {useEffect,useState} from 'react'
import {Activity,Star} from 'lucide-react'
import {MarketChart} from './MarketChart'
import type {Bar} from './api'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'
import './planner35.css'
import Phase92 from './Phase92'
import {queueWindow} from './daily92'
import Phase67 from './Phase67'
import {remaining} from './scanExpiry'

type Plan={
 action:string;state:string;style:string;scale:string;created:number;expires:number;score:number
 blocks:string[];flags:Record<string,boolean>;tf:Record<string,boolean>;tech:Record<string,number>
 entry:number;zone:number[];stop:number;targets:number[];profits:number[];investment:number;units:number;risk:number;rr:number;trail:number
 support:number;resistance:number;atr:number;corr:number|null;btc:number;spread:number;imbalance:number;pressure:number|null
}
type Scan={plan:Plan;bid:number;ask:number;bars:Bar[];valid:number;at:number;event:number}
type Item={symbol:string;id:number;state:string;plan:Plan;progress:{until?:number;entry?:number;stop?:number;reached?:number;exit?:number;pnl?:number;reason?:string;cause?:string}}
export type Report={at:number;feed:string;symbols:string[];scans:Record<string,Scan>;paused:boolean;weights:Record<string,number>
 queue:Item[];journal:Item[];news:string;headline?:{title:string;url:string}
 stats:{style:string;band:number;total:number;completed:number;gaps:number;wins:number;pnl:number|null;tp1:number}[]
 history:{day?:string[];swing?:string[];technical?:{rows:Record<string,{n:number;wins:number;mean:number|null}>}}}

export default function Planner35({overview=false,daily=false}:{overview?:boolean;daily?:boolean}){
 const {language,setLanguage,format:f,timestamp:time,t}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report>(),[tab,open]=useState(0),[symbol,select]=useState('BTCUSDT')
 const [error,fail]=useState(false),[offset,page]=useState(0),[refresh,reload]=useState(0)
 const [watch,save]=useState<string[]>(()=>{try{return JSON.parse(localStorage.getItem('watch35')||'[]')}catch{return []}})
 const labels:Record<string,string>={
 day:tr('ภายในวัน','Day'),swing:tr('สวิง','Swing'),position:tr('ระยะยาว','Position'),
 up:tr('ขาขึ้น','Uptrend'),down:tr('ขาลง','Downtrend'),volatile:tr('ผันผวนสูง','High volatility'),range:tr('ในกรอบ','Range'),
 trend:tr('แนวโน้ม 1D / 4H','1D / 4H trend'),technical:tr('EMA, MACD, RSI และ Bollinger','EMA, MACD, RSI and Bollinger'),
 structure:tr('โซนแนวรับ','Support zone'),flow:tr('แรงซื้อและสมุดคำสั่ง','Buy pressure and order book'),
 alignment:tr('แนวโน้มตรงกัน ≥4 กรอบ','At least four bullish frames'),news:tr('ข่าวและเหตุการณ์','News risk'),
 cost:tr('ผลตอบแทนหลังต้นทุน','After-cost reward'),btc:tr('BTC ลงแรงและสัมพันธ์สูง','Correlated BTC decline'),
 score:tr('คะแนนต่ำกว่า 70','Score below 70'),missing:tr('แหล่งข่าวไม่ครบ','Feed incomplete'),
 quiet:tr('ไม่พบข่าวใหม่ที่รับทันเวลาใน 1 ชม.','No timely news in the last hour'),recent:tr('พบข่าวใน 1 ชม.','Recent news'),
 HOLD:tr('รอก่อน','Hold'),WAIT_CONFIRM:tr('รอยืนยัน','Awaiting confirmation'),TRACKING:tr('ติดตามผลสมมติ','Tracking'),
 EXIT_PENDING:tr('รอราคาขาออก','Exit pending'),CLOSED:tr('ปิดการติดตาม','Closed'),CANCELLED:tr('ยกเลิก','Cancelled'),
 EXPIRED:tr('หมดอายุ','Expired'),INTERRUPTED:tr('ข้อมูลขาดช่วง','Interrupted'),stop:tr('จุดหยุด','Stop'),
 tp3:'TP3',time:tr('ครบเวลา','Time limit'),restart:tr('เริ่มระบบใหม่','Restart'),gap:tr('ราคาขาดช่วง','Quote gap'),pause:tr('พัก','Pause')}
 const unavailable=tr('ไม่พร้อมใช้งาน','Unavailable')
 const pct=(v?:number|null)=>v==null?'—':f(v*100)+'%'
 const heads=(a:string[])=><thead><tr>{a.map(v=><th key={v}>{v}</th>)}</tr></thead>
 useEffect(()=>{
  const c=new AbortController()
  let timer=0,stale=0
  async function load(){
   const start=performance.now(),wall=Date.now()
   try{
    const r=await fetch('/api/planner?offset='+offset,{cache:'no-store',signal:c.signal})
    if(!r.ok)throw Error()
    const x:Report=await r.json()
    if(c.signal.aborted)return
    clearTimeout(stale)
    function publish(){
     const elapsed=Math.max(performance.now()-start,Date.now()-wall)
     const scans:Report['scans']={}
     let next=Infinity
     for(const [s,v] of Object.entries(x.scans)){
      const limit=daily?queueWindow(x.queue.find(i=>i.symbol===s),x.at+elapsed):Infinity
      const ttl=Math.min(remaining(v,x.at,elapsed),limit)
      if(ttl>0){scans[s]=v;next=Math.min(next,ttl)}
     }
     set({...x,scans})
     if(Number.isFinite(next))stale=window.setTimeout(publish,Math.ceil(next))
    }
    publish();fail(false)
   }catch{clearTimeout(stale);if(!c.signal.aborted){set(undefined);fail(true)}}
   if(!c.signal.aborted)timer=window.setTimeout(load,1400)
  }
  void load()
  return ()=>{c.abort();clearTimeout(timer);clearTimeout(stale)}
 },[offset,refresh,daily])
 function star(s:string){
  const next=watch.includes(s)?watch.filter(v=>v!==s):[...watch,s]
  save(next)
  try{localStorage.setItem('watch35',JSON.stringify(next))}catch{ /* session only */ }
 }
 async function pause(){
  if(!data||!confirm(data.paused?tr('เริ่มเก็บแผนวิจัยต่อหรือไม่','Resume research?'):tr('พักและจบการติดตามแผน Phase 35 ที่ค้างอยู่หรือไม่','Pause and interrupt outstanding Phase 35 observations?')))return
  try{
   const r=await fetch('/api/planner/pause?paused='+!data.paused,{method:'POST',headers:{'X-Lab':'35'}})
   if(!r.ok)throw Error()
   reload(x=>x+1)
  }catch{alert(unavailable)}
 }

 const guidance:Record<string,string>={
  cost:tr('รอผลตอบแทนสุทธิที่ TP2 อย่างน้อย 1.25 เท่าของความเสี่ยงและสเปรดไม่เกิน 5 bp','Wait for TP2 reward/risk ≥1.25 and spread ≤5 bp.'),
  flow:tr('รอให้ทั้งปริมาณซื้อเชิงรุกและมูลค่าฝั่งเสนอซื้อเหนือกว่าฝั่งขาย','Wait for buyers to lead in both taker volume and displayed depth.'),
  news:tr('รอแหล่งข่าวครบและพ้นช่วงเฝ้าระวัง 1 ชั่วโมง','Wait for complete news coverage and the one-hour monitoring period.'),
  score:tr('คะแนนรวมยังต่ำกว่าเกณฑ์วิจัย 70 คะแนน','The score is below the 70-point research threshold.'),
  down:tr('แนวโน้มหลักยังเป็นขาลง จึงงดจำลองฝั่งซื้อ','A downtrend blocks hypothetical long entries.'),
  volatile:tr('ความผันผวนรายชั่วโมงสูงเกินเกณฑ์','Hourly volatility exceeds the limit.'),
  btc:tr('ราคาสัมพันธ์กับ BTC สูงและ BTC ลดลงเกิน 1% ในชั่วโมงล่าสุด','High BTC correlation while BTC fell over 1% in the last closed hour.')
 }
 if(daily)return <Phase92 data={data} labels={labels} guidance={guidance} error={error}/>
 if(overview)return <Phase67 data={data} labels={labels} guidance={guidance} error={error}/>
 if(!data)return <main className="workspace">{error?unavailable:'…'}</main>
 const scan=data.scans[symbol],queued=data.queue.find(x=>x.symbol===symbol)
 const item=tab===1?queued:undefined
 const p=item?.plan??scan?.plan
 const entries=tab===1?data.queue.map(x=>x.symbol):tab===2?data.symbols.filter(s=>watch.includes(s)):data.symbols
 const tabs=[tr('สแกนสด','Live Scan'),tr('คิวติดตาม','Active Queue')+' ('+data.queue.length+')',tr('รายการโปรด','Watchlist'),tr('สมุดบันทึก','Journal'),tr('วัดผล','Performance')]
 const detail=(plan:Plan,progress?:Item['progress'])=><dl className="hz-list">
 {[[tr('โซนเข้า','Entry zone'),plan.zone.map(v=>f(v,3)).join(' – ')],
 ['SL',f(progress?.stop??plan.stop,3)],[tr('เงินจำลอง USDT','Virtual USDT'),f(plan.investment)],
 [tr('จำนวนเหรียญ','Units'),f(plan.units,8)],[tr('เสี่ยง USDT','Risk USDT'),f(plan.risk)],['R/R · TP2',f(plan.rr)],
 ...plan.targets.map((v,i)=>['TP'+(i+1)+' · '+tr('ผลสุทธิ USDT','Net USDT'),f(v,3)+' / '+f(plan.profits[i])]),
 [tr('ระยะเลื่อนจุดหยุด','Trail distance'),f(plan.trail,3)],[tr('หมดเวลาเข้า','Entry deadline'),time(plan.expires)]].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
 </dl>
 const journal=(rows:Item[])=>rows.map(x=><details key={x.id} className="pb-3 border-b border-slate-800">
 <summary>#{x.id} · {x.symbol} · {time(x.plan.created)} · {labels[x.state]} · {x.plan.score}/100</summary>
 {detail(x.plan,x.progress)}
 <p>{x.plan.blocks.map(k=>labels[k]).join(' · ')}</p>
 <p>{tr('เข้าสมมติ','Observed entry')} {f(x.progress.entry,3)} · TP {x.progress.reached??0}/3 · {tr('ออก','Exit')} {f(x.progress.exit,3)} · {f(x.progress.pnl)} USDT · {labels[x.progress.reason??x.progress.cause??'']}</p>
 </details>)
 return <main className="workspace hz meta mx-auto planner35">
 <header className="desk-row"><Activity className="h-up"/><strong>PAPER DESK</strong><span className="tag">PLANNER · 35</span>
 <a href="http://127.0.0.1:8791/">{t('Phase 28 · Research center')} ↗</a>
 <a href="http://127.0.0.1:8798/?phase92">{tr('แผนวันนี้','Daily plans')} ↗</a>
 <a href="http://127.0.0.1:8798/?phase91">{tr('กู้ผลแผนขาดช่วง','Plan recovery')} ↗</a>
 <a href="http://127.0.0.1:8798/?phase90">{tr('โมเดลประเมินแผน','Plan quality')} ↗</a>
 <a href="http://127.0.0.1:8798/?phase89">{tr('คัดแผนตามตลาด','Market filters')} ↗</a>
 <a href="http://127.0.0.1:8798/?phase88">{tr('เทียบจุดขาย','Exit comparison')} ↗</a>
 <a href="http://127.0.0.1:8798/?phase87">{tr('เทียบจุดเข้าซื้อ','Entry comparison')} ↗</a>
 <a href="http://127.0.0.1:8798/?phase86">{tr('ตรวจสูตรแผนเทรด','Planner replay')} ↗</a>
 <a href="http://127.0.0.1:8791/?news34">{t('Phase 34 · News')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('แผนเทรดวิจัย','Research trading plans')}</h1>
 <p>{tr('ทุนสมมติ 10,000 USDT ต่อแผน · ไม่มีแผนอนุมัติ · ไม่ส่งคำสั่ง','10,000 hypothetical USDT per plan · No approvals · No orders')}</p></div>
 <button className="tag" onClick={pause}>{data.paused?tr('เริ่มวิจัยต่อ','Resume research'):tr('พักการติดตาม','Pause tracking')}</button></div>
 <div className="flex gap-3 flex-wrap"><span className={Object.keys(data.scans).length?'h-up':'gold'}>Binance Spot · {Object.keys(data.scans).length}/3</span>
 <span>{labels[data.news]}</span>{data.headline&&<a href={data.headline.url} target="_blank" rel="noreferrer">{data.headline.title} ↗</a>}
 {data.paused&&<b className="gold">{tr('พักการบันทึกอยู่','Recording paused')}</b>}</div>
 <nav className="meta-nav">{tabs.map((v,i)=><button key={i} aria-pressed={tab===i} onClick={()=>{open(i);if(i===1&&data.queue.length)select(data.queue[0].symbol);if(i===2&&watch.length)select(watch[0])}}>{v}</button>)}</nav>
 {tab<=2&&<>
 <div className="hz-grid">{entries.map(s=>{
  const view=data.scans[s],row=tab===1?data.queue.find(x=>x.symbol===s):undefined,plan=row?.plan??view?.plan
  return <section key={s} className={'panel panel-pad '+(symbol===s?'selected35':'')}>
   <div className="flex gap-3"><button className="grow text-left" onClick={()=>select(s)}>
    <strong>{s}</strong> <span className="hint">{plan&&labels[plan.style]}</span>
    <div className="mt-2">{view?'Bid '+f(view.bid)+' · Ask '+f(view.ask):unavailable}</div>
    {plan&&<div className="mt-2"><span className="gold">{labels[row?.state??plan.action]}</span> · {plan.score}/100</div>}
   </button><button aria-label={'★ '+s} aria-pressed={watch.includes(s)} onClick={()=>star(s)}><Star size={19} fill={watch.includes(s)?'#fbbf24':'none'}/></button></div>
  </section>})}</div>
 {!entries.length?<p>{tab===1?tr('ยังไม่มีแผนที่รอยืนยันหรือติดตาม','No pending observations'):tr('กดดาวในสแกนสดเพื่อเพิ่มเหรียญ','Star a symbol in Live Scan')}</p>:entries.includes(symbol)&&p&&<>
 <div className="layout35"><section className="panel panel-pad">
 <h2>{symbol} · {p.scale} · {labels[p.state]}</h2>
 {scan?<><p className="hint">{tr('ราคาสด','Live quote')} · {time(scan.event)} · {tr('แท่งปิด','Closed candles')}</p>
 <MarketChart fitLevels symbol={symbol+scan.plan.scale} bars={scan.bars} mark={scan.bid} levels={[
 {title:'Entry',price:p.entry,color:'#fbbf24'},{title:'SL',price:item?.progress.stop??p.stop,color:'#fb7185'},
 ...p.targets.map((price,i)=>({title:'TP'+(i+1),price,color:'#38d6b0'}))]}/></>:<p>{unavailable}</p>}
 <div className="desk-row">{Object.entries(p.tf).map(([k,v])=><b key={k} className={v?'h-up':'h-down'}>{k} {v?'↑':'↓'}</b>)}</div>
 <p>{tr('แนวรับ','Support')} {f(p.support)} · {tr('แนวต้าน','Resistance')} {f(p.resistance)} · ATR {f(p.atr,3)}</p>
 </section>
 <section className="panel panel-pad"><h2>{item?tr('แผนที่บันทึกไว้','Frozen plan'):tr('แผนตัวอย่างขณะนี้','Current preview')} · {labels[item?.state??p.action]}</h2>
 {detail(p,item?.progress)}
 <p className="hint">{tr('ผลกำไรสมมติขายเต็มจำนวนแต่ละเป้า ติดตามจน TP3 จุดหยุด หรือครบเวลา ราคาอาจข้ามจุดหยุด','Each target assumes full exit. Track to TP3, stop or timeout. Gaps can exceed planned risk.')}</p>
 </section></div>
 <section className="panel panel-pad"><h2>{tr('เหตุผลและเงื่อนไข','Reasons and conditions')} · {p.score}/100</h2>
 {item&&item.state!=='WAIT_CONFIRM'?<p>{labels[item.state]} · TP {item.progress.reached??0}/3</p>:<>
 <p className="gold">{p.blocks.length?tr('รอเงื่อนไข','Waiting on')+' · '+p.blocks.map(k=>labels[k]).join(' · '):tr('รอ Ask ในโซน พร้อมกรอบ 5 และ 15 นาทีเป็นขาขึ้น','Waiting for ask in zone and rising 5m and 15m trends')}</p>
 {p.blocks.map(k=><p key={k}>{guidance[k]}</p>)}
 {!item&&queued&&<button className="h-up" onClick={()=>open(1)}>{tr('ดูแผนที่ล็อกไว้ในคิว','View frozen plan in queue')} ↗</button>}
 </>}
 <dl className="hz-list">{Object.entries(data.weights).map(([k,v])=><div key={k}><dt>{labels[k]}</dt><dd className={p.flags[k]?'h-up':'hint'}>{p.flags[k]?v:0} / {v}</dd></div>)}</dl>
 <p className="hint">{tr('คะแนนตามกฎ ไม่ใช่โอกาสชนะ · สแกนสดเป็นค่าปัจจุบัน บันทึกครั้งแรกต่อแท่ง 5 นาที','Rule score, not win probability · Live previews update. First observation per 5m bar is frozen.')}</p>
 <details><summary>{tr('ข้อมูลเบื้องหลัง','Signal inputs')}</summary>
 <dl className="hz-list">{Object.entries(p.tech).map(([k,v])=><div key={k}><dt>{k.toUpperCase()}</dt><dd>{f(v,3)}</dd></div>)}</dl>
 <p>BTC {pct(p.btc)} · {tr('สหสัมพันธ์','Correlation')} {f(p.corr)} · Spread {f(p.spread,3)} bp · Book {f(p.imbalance)}% · Flow {pct(p.pressure)}</p></details></section>
 </>}
 {tab===1&&<section className="panel panel-pad">{journal(data.queue)}</section>}</>}
 {tab===3&&<section className="panel panel-pad"><h2>{tr('ประวัติแผนวิจัย','Research journal')}</h2>{journal(data.journal)}
 <div className="desk-row"><button disabled={!offset} onClick={()=>page(offset-30)}>← {tr('ใหม่กว่า','Newer')}</button><button disabled={data.journal.length<30} onClick={()=>page(offset+30)}>{tr('เก่ากว่า','Older')} →</button></div></section>}
 {tab===4&&<><section className="panel panel-pad"><h2>{tr('ติดตามสดตามช่วงคะแนน','Forward observations by score')}</h2>
 <div className="table-scroll"><table>{heads([tr('ประเภท','Style'),tr('คะแนน','Score'),tr('แผน','Plans'),tr('ปิดแล้ว','Closed'),tr('ขาดช่วง','Gaps'),'TP1',tr('อัตราชนะ','Win rate'),'USDT'])}
 <tbody>{data.stats.map(v=><tr key={v.style+v.band}><td>{labels[v.style]}</td><td>{v.band}–{Math.min(100,v.band+9)}</td><td>{v.total}</td><td>{v.completed}</td><td>{v.gaps}</td><td>{v.tp1}</td><td>{v.completed?pct(v.wins/v.completed):'—'}</td><td>{f(v.pnl)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('อัตราชนะและผลรวมเฉพาะแผนที่ติดตามจนปิด แผนต่าง ๆ ใช้ทุนแยกกัน','Win rate and total use completed observations only. Each plan has independent capital.')}</p></section>
 <section className="panel panel-pad"><h2>{tr('ทดสอบย้อนหลังเฉพาะระดับราคา','Historical price-level check')}</h2>
 <p>{tr('วัดสูงสุด 3 ชั่วโมง ไม่รวมคะแนนข่าวและสมุดคำสั่ง · ไม่ใช้อนุมัติ','Three-hour horizon without news or order book scores · Excluded from approvals')}</p>
 {data.history.technical?Object.entries(data.history.technical.rows).map(([s,r])=><div className="desk-row" key={s}>{s} · {tr('ชนะ','Wins')} {r.wins}/{r.n} · {tr('เฉลี่ย','Mean')} {pct(r.mean)}</div>):unavailable}
 <a href="http://127.0.0.1:8791/?swing31">Swing ↗ {data.history.swing?.length??'—'}</a> · <a href="http://127.0.0.1:8791/?day32">Day ↗ {data.history.day?.length??'—'}</a> · <a href="http://127.0.0.1:8791/?scalp33">Scalping ↗ {tr('ปิดอยู่','Disabled')}</a>
 </section></>}
 </main>
}
