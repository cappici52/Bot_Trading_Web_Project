import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Trade={t:number;symbol:string;entry:number;stop:number;target:number;units:number;risk:number;rr:number;exit:number;exitBar:number;profit:number;reason:string;vwap:number;poc:number;support:number;resistance:number;corr:number;atr:number}
type Group=Record<string,{n:number;net:number}>
type Result={n:number;net:number;cost:number;dd:number;sharpe:number;stress:number;folds:number[];failed:string[];signals:number;rejected:number;wins:number;symbols:Group;regime:Group;examples:Trade[];lower:number;excess:number}
type Report={rows:Record<string,Result>;days:number;start:number;end:number;rank:string[];candidates:string[]}

export default function Day32(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Report>(),[error,fail]=useState(false),[rule,select]=useState('')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/day32',{signal:c.signal}).then(r=>{if(!r.ok)throw Error();return r.json()})
   .then(set).catch(()=>{if(!c.signal.aborted)fail(true)})
  return ()=>c.abort()
 },[])
 const stamp=(t:number)=>new Intl.DateTimeFormat(language==='th'?'th-TH':'en-GB',{timeZone:'Asia/Bangkok',calendar:'gregory',dateStyle:'medium',timeStyle:'short'}).format(t)
 const labels:Record<string,string>={
  base:tr('ทะลุแนวต้านพื้นฐาน','Basic breakout'),breakout:tr('ทะลุแนวต้านตามเทรนด์','Trend breakout'),
  pullback:tr('ย่อกลับเหนือ VWAP','VWAP pullback'),sweep:tr('หลุดแล้วกลับเหนือแนวรับ','Liquidity sweep'),
  up:tr('ขาขึ้น','Up'),mixed:tr('สัญญาณผสม','Mixed'),down:tr('ขาลง','Down'),
  count:tr('อย่างน้อย 50 เทรด','≥50 trades'),profit:tr('กำไรสุทธิ','Positive net'),
  stress:tr('กำไรเมื่อต้นทุนเพิ่ม','Positive stress'),folds:tr('กำไรครบ 3 ช่วง','All periods profitable'),
  drawdown:'DD ≤12%',pf:'PF ≥1.5',lower:tr('ขอบล่างเป็นบวก','Positive lower bound'),
  baseline:tr('ชนะกฎพื้นฐาน','Beat baseline'),stop:tr('ตัดขาดทุน','Stop'),target:tr('ถึงเป้า','Target'),
  gap:tr('เปิดข้ามระดับ','Gap'),timeout:tr('หมดเวลา','Time limit')}
 const reasons:Record<string,string>={
  base:tr('แท่ง 15 นาทีปิดเหนือจุดสูงสุด 4 ชั่วโมงก่อนหน้า แล้วแท่ง 5 นาทียืนยัน','15m close above prior 4h high, followed by 5m confirmation'),
  breakout:tr('ทะลุแนวต้านในขาขึ้น โครงสร้างรายชั่วโมงยกสูง ราคาเหนือ VWAP และ POC วันก่อน','Breakout with higher hourly highs and lows, above VWAP and prior POC in an uptrend'),
  pullback:tr('ขาขึ้น ย่อลงแตะ VWAP และปิดกลับขึ้น อยู่เหนือ POC วันก่อน','Uptrend with a VWAP test and reclaim above prior POC'),
  sweep:tr('หลุดแนวรับ 4 ชั่วโมงแล้วปิดกลับเหนือแนวรับ ยังต่ำกว่า VWAP และไม่อยู่ในขาลง','Reclaim prior 4h support below VWAP outside a downtrend')}
 const pct=(n:number)=>f(100*n)+'%'
 const color=(n:number)=>n<0?'h-down':n>0?'h-up':'hint'
 const heads=(names:string[])=><thead><tr>{names.map(n=><th key={n}>{n}</th>)}</tr></thead>
 const k=rule||report?.rank[0]||'',r=report?.rows[k]
 function groups(title:string,g:Group){
  return <section className="panel panel-pad"><h2>{title}</h2>
  {Object.entries(g).map(([s,v])=><div key={s} className="desk-row"><strong>{labels[s]??s}</strong>
   <span className="hint">{v.n} {tr('เทรด','trades')}</span>
   <b className={'ms-auto '+color(v.net)}>{v.n?f(v.net)+' USDT':'—'}</b></div>)}</section>
 }
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">DAY · 32</span>
 <a href="/">← {tr('ศูนย์วิจัย','Research center')}</a><a href="/?swing31">Swing Trading ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>Phase 32 · Day Trading</h1>
 <p>{tr('วิจัยย้อนหลังเท่านั้น · Binance Spot · ปิดทุกสถานะภายในวันตามเวลาไทย','Historical research only · Binance Spot · Flat by Bangkok midnight')}</p></div></div>
 {!report||!r?<p>{error?tr('คลังข้อมูลไม่พร้อมใช้งาน','Archive unavailable'):tr('กำลังประมวลผล…','Processing…')}</p>:<>
 <section className="panel panel-pad">
 <strong className="gold">{report.candidates.length?tr('รอตรวจสอบเพิ่ม','Needs further study')+' · '+report.candidates.join(', '):tr('ไม่มีกลยุทธ์ผ่านเกณฑ์วิจัย · งดเปิดสถานะ','No rule passed screening · no entries')}</strong>
 <p>{stamp(report.start)} – {stamp(report.end-1)} · {report.days} {tr('วัน','days')} · 10,000 USDT</p>
 <div className="table-scroll"><table>{heads([tr('เรียงตาม Sharpe','Rank by Sharpe'),tr('เทรด','Trades'),tr('ก่อนต้นทุน','Gross'),tr('ต้นทุน','Costs'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','Stress ×1.5'),'Max DD','Sharpe'])}
 <tbody>{report.rank.map(s=>{const v=report.rows[s];return <tr key={s} className={k===s?'h-selected':''} onClick={()=>select(s)}>
 <td><button aria-pressed={k===s} onClick={()=>select(s)}>{labels[s]}</button></td><td>{v.n}</td>
 <td>{f(v.net*10000+v.cost)}</td><td>{f(v.cost)}</td><td className={color(v.net)}>{pct(v.net)}</td><td>{pct(v.stress)}</td><td>{pct(v.dd)}</td><td>{f(v.sharpe)}</td></tr>})}</tbody></table></div>
 <p className="hint">{tr('เลือกแถวเพื่อดูรายละเอียด · ก่อนต้นทุนและต้นทุนแสดงเป็น USDT · ต้นทุนจำลอง 0.15% ต่อขา','Select a row for details · Gross and costs in USDT · Assumed 0.15% per side')}</p></section>
 <section className="panel panel-pad">
 <h2>{labels[k]}</h2><p>{reasons[k]}</p>
 <dl className="hz-list">{[
 [tr('สัญญาณ','Signals'),String(r.signals)],[tr('ตัดออกเพราะผลตอบแทนต่อความเสี่ยง','Rejected by reward/risk'),String(r.rejected)],
 [tr('ชนะ','Wins'),r.wins+' / '+r.n],[tr('สุทธิ USDT','Net USDT'),f(r.net*10000)],
 [tr('ขอบล่างรายวัน (bp)','Daily floor (bp)'),f(r.lower*10000)],
 ...r.folds.map((n,i)=>[tr('ช่วง 100 วันที่ ','100-day period ')+(i+1),pct(n)])
 ].map(([s,n])=><div key={s}><dt>{s}</dt><dd>{n}</dd></div>)}</dl>
 <p className="gold">{tr('ยังไม่ผ่าน','Failed checks')} · {r.failed.filter(v=>v!=='baseline'||k!=='base').map(v=>labels[v]).join(' · ')||'—'}</p>
 <p className="hint">{tr('ถือครั้งละหนึ่งสถานะ สูงสุด 3 เทรดต่อวัน สัญญาณอาจซ้อนกัน · ใช้ข้อมูลที่เคยวิจัยแล้ว','One position at a time, up to three trades a day. Signals may overlap. Previously studied archive.')}</p>
 </section>
 <div className="hz-grid">{groups(tr('แยกตามคู่เหรียญ','By symbol'),r.symbols)}{groups(tr('แนวโน้ม 1D และ 4H','1D and 4H regime'),r.regime)}</div>
 <section className="panel panel-pad"><h2>{tr('ตัวอย่างย้อนหลัง 3 รายการล่าสุด · ไม่ใช่ราคาสด','Last three historical examples · no live prices')}</h2>
 {r.examples.slice().reverse().map(e=><details key={e.t}>
 <summary>{e.symbol} · {stamp(e.t)} · {labels[e.reason]} · {f(e.profit)} USDT</summary>
 <dl className="hz-list">{[
 [tr('เข้า','Entry'),e.entry],['SL',e.stop],['TP',e.target],[tr('ออก','Exit'),e.exit],[tr('จำนวน','Units'),e.units],
 [tr('เสี่ยง USDT','Risk USDT'),e.risk],['R/R',e.rr],['VWAP',e.vwap],['POC',e.poc],['ATR',e.atr],
 [tr('แนวรับ','Support'),e.support],[tr('แนวต้าน','Resistance'),e.resistance],[tr('สหสัมพันธ์ BTC','BTC correlation'),e.corr]
 ].map(([s,n])=><div key={s}><dt>{s}</dt><dd>{f(Number(n),4)}</dd></div>)}</dl>
 <p>{tr('แท่ง 5 นาทีที่ออกเริ่มเวลา','Exit bar opens at')} {stamp(e.exitBar)}</p></details>)}
 <p className="hint">{tr('VWAP และ POC ประมาณจากแท่ง 5 นาที · ตัวเลขไม่ใช้ส่งคำสั่งซื้อขาย','VWAP and POC estimated from 5m candles. No order routing.')}</p></section>
 </>}
 </main>
}
