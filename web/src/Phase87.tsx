import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Score={n:number;wins:number;gross:number;net:number;stress:number;missed:number;avoided:number;added:number;missedProfit:number;avoidedLoss:number;cashBound?:number;baseBound?:number}
type Group={total:number;excluded:number;scores:Record<string,Score>}
type Report={periods:Record<string,Record<string,Group>>;passed:string[]}

export default function Phase87(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>()
 const [group,select]=useState('all')
 const [rule,pick]=useState('cost')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study87.json',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!data)return <main className="workspace">{data===null?tr('ยังไม่มีรายงาน รัน python -m server.phase87','Report unavailable. Run python -m server.phase87'):'…'}</main>
 const names:Record<string,string>={base:tr('สูตรเดิม','Original'),dip:tr('รอย่อลึก','Deeper dip'),reversal:tr('แท่งกลับตัว','Reversal'),aligned:tr('ยืนยันหลายกรอบ','Alignment'),retest:tr('ทะลุแล้วย่อ','Retest'),cost:tr('คุ้มต้นทุน','Cost filter')}
 const descriptions:Record<string,string>={
  base:tr('เข้าที่ราคาเปิดนาทีในโซนเดิม เมื่อแนวโน้ม 5 และ 15 นาทีขึ้น','Enter on a minute open in the original zone with rising 5m and 15m trends.'),
  dip:tr('ซื้อเมื่อย่อลงจากจุดเข้าเดิม 0.35–0.50 ATR','Buy 0.35–0.50 ATR below the original entry.'),
  reversal:tr('รอแท่งนาทีแดง ตามด้วยแท่งเขียวปิดเหนือจุดสูงสุดของแท่งแดง แล้วเข้าในโซนเดิม','Require a green minute close above the previous red candle high before a zone entry.'),
  aligned:tr('แนวโน้ม 1 และ 4 ชั่วโมงต้องขึ้นด้วย','Also require rising 1h and 4h trends.'),
  retest:tr('รอแท่ง 5 นาทีปิดเหนือแนวต้าน แล้วเข้าเมื่อราคาเปิดกลับมาอยู่เหนือแนวต้านไม่เกิน 0.15 ATR และต่ำกว่า TP1','After a 5m breakout close, enter up to 0.15 ATR above resistance and below TP1.'),
  cost:tr('เข้าในโซนเดิมเมื่อกำไรสุทธิที่ TP2 อย่างน้อย 1.5 เท่าของความเสียหายที่ SL แม้เพิ่มต้นทุน 50%','Require net TP2 reward of at least 1.5 times stop risk at 50% higher costs.')}
 const groups:Record<string,string>={all:tr('ทั้งหมด','All'),BTCUSDT:'BTC',ETHUSDT:'ETH',SOLUSDT:'SOL',day:tr('ภายในวัน','Day'),swing:'Swing',position:tr('ถือยาว','Position')}
 const periods=Object.entries(data.periods).map(([year,g])=>({year,...g[group]}))
 const money=(v:number)=><b className={v<0?'h-down':v>0?'h-up':''}>{v>0?'+':''}{f(v,2)}</b>
 const sum=(k:string,field:'n'|'wins'|'net'|'stress')=>periods.reduce((a,p)=>a+p.scores[k][field],0)
 const head=(labels:string[])=><thead><tr>{labels.map(v=><th key={v}>{v}</th>)}</tr></thead>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">87 · {tr('จำลองย้อนหลัง','Historical replay')}</span>
 <a className="h-up" href={routes[88]}>{tr('เทียบจุดขาย','Exit comparison')} ↗</a>
 <a className="h-up" href={routes[86]}>Phase 86 ↗</a><a className="h-up" href={routes[35]}>{tr('แผนเทรด','Planner')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header"><div><h1>{tr('รอจังหวะเข้าซื้อแบบไหนคุ้มกว่า','Comparing entry rules')}</h1>
 <p>{tr('แผนตั้งต้นเดียวกัน · เม.ย.–ก.ค. ของแต่ละปี · หน่วย USDT','Same starting plans · April–July each year · USDT')}</p></div></div>
 <section className="panel panel-pad">
 <h2 className="gold">{data.passed.length?data.passed.map(k=>names[k]).join(' · '):tr('ยังไม่มีวิธีใหม่ผ่านเกณฑ์รวมทั้งสองช่วง','No alternative cleared the full checks in both windows')}</h2>
 <div className="meta-nav my-3 flex-wrap">{Object.entries(groups).map(([k,v])=><button key={k} aria-pressed={group===k} onClick={()=>select(k)}>{v}</button>)}</div>
 <p>{periods.map(p=>p.year+' · '+(p.total-p.excluded)+' '+tr('แผน เทียบไม่ได้ ','plans, excluded ')+p.excluded).join('   /   ')}</p>
 <div className="table-scroll"><table>{head([tr('เลือกวิธี','Select rule'),tr('ชนะ / ปิด','Wins / closed'),tr('อัตราชนะ','Win rate'),tr('สุทธิ 2024','Net 2024'),tr('สุทธิ 2025','Net 2025'),tr('รวมสุทธิ','Net total'),tr('รวมเมื่อต้นทุน ×1.5','Total at 1.5× costs')])}
 <tbody>{Object.entries(names).map(([k,v])=>{
  const n=sum(k,'n'),w=sum(k,'wins')
  return <tr key={k} className={rule===k?'h-selected':''}><td><button aria-pressed={rule===k} onClick={()=>pick(k)}>{v}</button></td>
  <td>{w} / {n}</td><td>{n?f(100*w/n,2)+'%':'—'}</td>{periods.map(p=><td key={p.year}>{money(p.scores[k].net)}</td>)}<td>{money(sum(k,'net'))}</td><td>{money(sum(k,'stress'))}</td></tr>
 })}</tbody></table></div>
 <p className="hint">{tr('กดชื่อวิธีเพื่อดูผลแยกปี แผนที่ไม่เข้าให้ผลเป็นศูนย์ อัตราชนะนับเฉพาะแผนที่ปิดแล้ว','Choose a rule below to inspect annual results. Skipped entries earn zero. Win rates use closed trades only.')}</p>
 </section>
 <section className="panel panel-pad mt-4">
 <h2>{names[rule]} · {groups[group]}</h2><p>{descriptions[rule]}</p>
 <div className="grid gap-4 md:grid-cols-2 my-4">{periods.map(p=>{
  const s=p.scores[rule]
  return <article className="panel panel-pad" key={p.year}>
  <h2>{p.year} · {s.wins} / {s.n} {tr('ชนะ / ปิด','wins / closed')}</h2>
  <p>{tr('ส่วนต่างจากสูตรเดิม','Difference vs original')} {money(s.net-p.scores.base.net)}</p>
  <p>{tr('ก่อนต้นทุน','Gross')} {money(s.gross)} · {tr('ต้นทุน','Costs')} {f(s.gross-s.net,2)}</p>
  <p>{tr('สุทธิเมื่อต้นทุนสูง','Stressed net')} {money(s.stress)}</p>
  <p>{tr('พลาดกำไร','Skipped winners')} {s.missed} ({f(s.missedProfit,2)} USDT)</p>
  <p>{tr('เลี่ยงขาดทุน','Skipped losses')} {s.avoided} ({f(s.avoidedLoss,2)} USDT)</p>
  <p>{tr('เข้าเพิ่มจากเดิม','New fills')} {s.added}</p>
  {s.cashBound!=null&&s.baseBound!=null&&<p className="hint">{tr('ขอบล่างเมื่อต้นทุนสูง เทียบเงินสด / สูตรเดิม','Stressed lower bound vs cash / original')} {money(s.cashBound)} / {money(s.baseBound)}</p>}
  </article>
 })}</div>
 <p className="hint">{tr('เกณฑ์รวมทุกเหรียญต้องปิดอย่างน้อย 100 แผนต่อช่วง กำไรเมื่อต้นทุนสูงและขอบล่างทั้งสองค่าเป็นบวก สุ่มซ้ำเป็นช่วง 30 วัน 20,000 ครั้ง','Across all assets each window needs 100 closes, positive stressed profit and both lower bounds above zero. 20,000 paired 30-day block draws.')}</p>
 <p className="gold">{tr('ใช้ข้อมูลเก่าที่เคยศึกษา แผนอาจทับซ้อนกัน ไม่มีพอร์ตร่วม ไม่มีข้อมูลข่าวและราคาเสนอซื้อขายครบ ไม่เปลี่ยนแผนสด','Reused history. Hypothetical plans may overlap without shared capital. News and quote history incomplete. No live changes.')}</p>
 </section></main>
}
