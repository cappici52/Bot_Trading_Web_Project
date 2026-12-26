import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import Diagnostics31 from './Diagnostics31'
import './horizons.css'
import './meta.css'

type Example={symbol:string;start:number;entry:number;stop:number;target:number;units:number;risk:number;profit:number;reason:string}
type Score={n:number;net:number;stress:number;dd:number;cost:number;folds:number[];sharpe:number;checks:Record<string,boolean>;examples:Example[]}
type Panel={rank:string[];rows:Record<string,Score>}
type Report={dev:Panel;repeat:Panel;accounts:string[];cuts:number[]}

export default function Swing31(){
 const {language,setLanguage,format:f,timestamp}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report>(),[failed,fail]=useState(false)
 const [repeat,choose]=useState(false)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/swing',{signal:c.signal}).then(r=>{if(!r.ok)throw Error();return r.json()})
   .then(set).catch(()=>{if(!c.signal.aborted)fail(true)})
  return ()=>c.abort()
 },[])
 const panel=repeat?data?.repeat:data?.dev
 const pct=(v:number)=>f(v*100)+'%'
 const names:Record<string,string>={
  trend:tr('EMA 20 ตัดขึ้นเหนือ EMA 50 · 14 วัน','EMA 20 crosses above EMA 50 · 14 days'),
  breakout:tr('ปิดเหนือจุดสูงสุด 20 วันก่อนหน้า · 10 วัน','Close above prior 20-day high · 10 days'),
  pullback:tr('ย่อแล้วกลับเหนือ EMA 20 ในขาขึ้น · 7 วัน','Recover EMA 20 in an uptrend · 7 days'),
  reversion:tr('กลับเหนือขอบล่าง Bollinger · 2 วัน','Reclaim lower Bollinger band · 2 days')}
 const gates:Record<string,string>={count:tr('อย่างน้อย 300 เทรด','≥300 trades'),profit:tr('กำไรสุทธิเป็นบวก','Positive net'),stress:tr('กำไรเมื่อเพิ่มต้นทุน','Positive stress'),folds:tr('กำไรทุกช่วง','All folds positive'),dd:'DD ≤12%',pf:'PF ≥1.5',lower:tr('ขอบล่างสถิติเป็นบวก','Positive bootstrap floor')}
 const heads=(a:string[])=><thead><tr>{a.map(s=><th key={s}>{s}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">SWING · 31</span>
 <a href="/">← {tr('ศูนย์วิจัย','Research center')}</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>Phase 31 · Swing Trading</h1>
 <p>{tr('วิจัยย้อนหลังเท่านั้น · ถือสูงสุด 2–14 วันตามกฎ อาจออกก่อนเมื่อถึงจุดตัดขาดทุนหรือเป้ากำไร','Historical research only · 2–14 day limits with earlier protective exits')}</p></div></div>
 {!data||!panel?<p>{failed?tr('ไม่มีข้อมูล ตรวจคลังราคาในเครื่อง','Local archive unavailable'):'…'}</p>:<>
 <section className="panel panel-pad"><div className="desk-row">
 <strong className="gold">{data.accounts.length?data.accounts.join(', '):tr('ยังไม่มีพอร์ตที่ผ่านทั้งสองชุด · งดเปิดสถานะ','No strategy passed both panels · no entries')}</strong></div>
 <p>{tr('ข้อมูลรายวัน Binance Spot · เลือกไม่เกิน 10 คู่จากค่ามัธยฐานมูลค่าซื้อขาย 30 วัน ขั้นต่ำ 5 ล้าน USDT · ชุดตรวจซ้ำเคยใช้ในงานวิจัยอื่น','Binance Spot daily bars · top 10 by trailing 30-day median turnover ≥5M USDT · repeat panel used in earlier research')}</p>
 <div className="desk-row">{[tr('พัฒนา · 50 คู่','Development · 50 pairs'),tr('ตรวจซ้ำ · 10 คู่','Repeat · 10 pairs')].map((s,i)=>
 <button key={s} aria-pressed={repeat===!!i} className={repeat===!!i?'h-up':'hint'} onClick={()=>choose(!!i)}>{s}</button>)}</div>
 <div className="table-scroll"><table>{heads([tr('เรียงตาม Sharpe','Rank by Sharpe'),tr('เทรด','Trades'),tr('สุทธิ','Net'),tr('ต้นทุน ×1.5','Stress ×1.5'),'Max DD',tr('ต้นทุน USDT','Costs USDT'),'Sharpe','2022','2023','2024 YTD'])}
 <tbody>{panel.rank.map(k=>{const r=panel.rows[k];return <tr key={k}><td>{k}</td><td>{r.n}</td><td className={r.net>0?'h-up':'h-down'}>{pct(r.net)}</td><td>{pct(r.stress)}</td><td>{pct(r.dd)}</td><td>{f(r.cost)}</td><td>{f(r.sharpe)}</td>{r.folds.map((v,i)=><td key={i}>{pct(v)}</td>)}</tr>})}</tbody></table></div>
 <p className="hint">{timestamp(data.cuts[0])} – {timestamp(data.cuts[3]-1)} · {tr('ทุน 10,000 USDT · ต้นทุนสมมติ 0.15% ต่อขา','10,000 USDT · assumed 0.15% per side')}</p></section>
 <Diagnostics31 repeat={repeat}/>
 {panel.rank.map(k=>{const r=panel.rows[k];return <section className="panel panel-pad" key={k}>
 <h2>{k} · {names[k]}</h2>
 <p className="gold">{tr('เกณฑ์ที่ไม่ผ่าน','Failed checks')} · {Object.keys(gates).filter(g=>!r.checks[g]).map(g=>gates[g]).join(' · ')||'—'}</p>
 <details><summary>{tr('ตัวอย่างแผนย้อนหลัง ห้ามใช้เป็นราคาปัจจุบัน','Historical examples only, never live quotes')}</summary>
 <div className="table-scroll"><table>{heads([tr('วันที่เข้า','Entry date'),tr('คู่','Pair'),tr('เข้าซื้อ','Entry'),'SL','TP',tr('จำนวน','Units'),tr('เสี่ยง USDT','Risk USDT'),tr('ผล USDT','Net USDT')])}
 <tbody>{r.examples.map((e,i)=><tr key={i}><td>{timestamp(e.start)}</td><td>{e.symbol}</td><td>{f(e.entry,6)}</td><td>{f(e.stop,6)}</td><td>{f(e.target,6)}</td><td>{f(e.units,6)}</td><td>{f(e.risk)}</td><td>{f(e.profit)}</td></tr>)}</tbody></table></div></details></section>})}</>}
 </main>
}
