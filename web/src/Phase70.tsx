import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import {routes} from './navigation36'
import './horizons.css'
import './meta.css'

type Score={n:number;dates:number;wins:number;mean:number|null;normal:number|null;stress:number|null}
type Panel={start:number;end:number;slots:number;missing:number;coverage:number;scores:Record<string,Score>
 failed:string[];halves?:number[];assets?:Record<string,Record<string,Score>>;cash?:number;edge?:number}
type Report={pick:string|null;dev:Panel;test:Panel|null;passed:boolean}

export default function Phase70(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [r,set]=useState<Report|null>()
 const [key,choose]=useState<'dev'|'test'>('test')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/study70.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(v=>{if(!c.signal.aborted)set(v)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 if(!r)return <main className="workspace">{r===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</main>
 const p=r[key]??r.dev
 const date=(t:number)=>new Date(t).toISOString().slice(0,10)
 const cash=(v?:number|null)=>v==null?'—':<span className={v<0?'h-down':v>0?'h-up':''}>{f(v,3)}</span>
 const names:Record<string,string>={support:tr('แนวรับ','Support'),pullback:tr('รอย่อ','Pullback'),
 atr:'1.5 ATR',structure:tr('ใต้แนวรับ','Below support'),resistance:tr('แนวต้าน','Resistance'),
 legacy:tr('กฎราคาเดิม','Original price rule')}
 const failure:Record<string,string>={count:tr('เข้าอย่างน้อย 50 ครั้ง','At least 50 trades'),dates:tr('อย่างน้อย 20 วัน','At least 20 days'),
 coverage:tr('ข้อมูลครบ 99%','99% coverage'),halves:tr('กำไรทั้งสองครึ่ง','Positive in both halves'),
 cash:tr('ขอบล่างเทียบเงินสดเป็นบวก','Positive lower bound vs cash'),edge:tr('ขอบล่างเทียบกฎเดิมเป็นบวก','Positive lower bound vs original')}
 const rule=(k:string)=>k==='legacy'?names.legacy:k.split('-').map(v=>names[v]??v+'R').join(' · ')
 const selected=r.pick?p.scores[r.pick]:null
 const table=(scores:Record<string,Score>)=><div className="table-scroll"><table>
 <thead><tr>{[tr('เข้า · หยุด · เป้า','Entry · Stop · Target'),tr('เทรด','Trades'),tr('วัน','Days'),tr('ชนะ','Wins'),tr('อัตราชนะ','Win rate'),tr('สุทธิ/เทรด','Net/trade'),tr('สุทธิ/รอบ','Net/slot'),tr('ต้นทุน ×1.5 ต่อรอบ','1.5× costs/slot')].map(v=><th key={v}>{v}</th>)}</tr></thead>
 <tbody>{Object.entries(scores).sort(([a,x],[b,y])=>a==='legacy'?-1:b==='legacy'?1:(y.stress??0)-(x.stress??0)).map(([k,x])=>
 <tr key={k} className={k===r.pick?'h-selected':''}><td>{k===r.pick?'★ ':''}{rule(k)}</td><td>{x.n}</td><td>{x.dates}</td><td>{x.wins}</td>
 <td>{x.n?f(100*x.wins/x.n,1)+'%':'—'}</td><td>{cash(x.mean)}</td><td>{cash(x.normal)}</td><td>{cash(x.stress)}</td></tr>)}</tbody></table></div>
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">70 · {tr('ย้อนหลังเท่านั้น','Historical only')}</span>
 <a className="h-up" href={routes[71]}>{tr('แรงซื้อและพฤติกรรมราคา','Order flow and price patterns')} ↗</a>
 <a className="h-up" href={routes[69]}>{tr('ตรวจแผนที่ไม่ได้เข้า','Skipped plan audit')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('เปรียบเทียบจุดเข้าและออก','Entry and exit comparison')}</h1>
 <p>BTC · ETH · SOL / USDT · {tr('ข้อมูล Binance ราย 1 นาที · ทุนอ้างอิง 10,000 USDT · ไม่มีคำสั่งซื้อขาย','Binance 1-minute bars · 10,000 USDT reference · No orders')}</p></div></div>
 <section className="panel panel-pad">
 <h2 className={r.passed?'h-up':'gold'}>{r.passed?tr('ผ่านเกณฑ์ทั้งสองช่วง','Passed both periods'):tr('ยังไม่ผ่านครบทั้งสองช่วง','Did not pass both periods')}</h2>
 <p>{tr('คัดเลือกจาก 16 แบบในปี 2024','Selected from 16 rules in 2024')} · {r.pick?rule(r.pick):tr('ไม่มีวิธีเข้าเกณฑ์','No eligible selection')}</p>
 <div className="meta-nav my-4">{(['dev','test'] as const).map(k=><button key={k} disabled={!r[k]} aria-pressed={p===r[k]} onClick={()=>choose(k)}>
 {k==='dev'?tr('คัดเลือก 2024','Development 2024'):tr('ตรวจซ้ำ 2025','Validation 2025')}</button>)}</div>
 <p>{date(p.start)} – {date(p.end-1)} UTC · {tr('รอบรายเหรียญ','Asset slots')} {p.slots} · {tr('ข้อมูลขาด','Missing')} {p.missing}</p>
 {selected&&<div className="hz-grid my-4">{[[tr('สุทธิต่อเทรด','Net per trade'),selected.mean],[tr('สุทธิต่อรอบ','Net per slot'),selected.normal],
 [tr('ส่วนต่างจากกฎเดิมต่อรอบ','Difference vs original per slot'),(selected.normal??0)-(p.scores.legacy.normal??0)]].map(([k,v])=>
 <div className="rounded border border-slate-700 p-4" key={String(k)}><p className="hint">{k} · USDT</p><strong className="text-2xl">{cash(v as number|null)}</strong></div>)}</div>}
 {table(p.scores)}
 <p className="hint">{tr('ค่าเฉลี่ยเป็น USDT รอบที่ไม่เข้าเป็นศูนย์ต่อรอบ ค่าต่อเทรดคิดเฉพาะที่เข้า ไม่มีการทบต้น','USDT averages. Skipped slots count as zero per slot. Trade averages use entries only. No compounding.')}</p>
 </section>
 <section className="panel panel-pad mt-4"><h2>{tr('หลักฐานของวิธีที่เลือก','Evidence for selected rule')}</h2>
 <p className="gold">{tr('เกณฑ์ที่ไม่ผ่านในช่วงนี้','Unmet in this period')} · {p.failed.map(k=>failure[k]).join(' · ')||'—'}</p>
 {p.halves&&<><p>{tr('สุทธิต่อรอบครึ่งแรก / ครึ่งหลัง','First / second half per slot')} · {cash(p.halves[0])} / {cash(p.halves[1])}</p>
 <p>{tr('ขอบล่างเมื่อต้นทุนสูง เทียบเงินสด / กฎเดิม','Stressed lower bounds vs cash / original')} · {cash(p.cash)} / {cash(p.edge)}</p></>}
 <p className="hint">{tr('สุ่มช่วง 7 วันพร้อมกันทุกเหรียญ 10,000 ครั้ง ปรับสำหรับ 32 การเปรียบเทียบ ข้อมูลเคยใช้วิจัยแล้ว','10,000 joint seven-day block resamples adjusted for 32 comparisons. Prior research used these dates.')}</p>
 {Object.entries(p.assets??{}).map(([s,rows])=><details key={s} className="my-3"><summary>{s}</summary>{table(rows)}</details>)}</section>
 <section className="panel panel-pad mt-4"><h2>{tr('วิธีอ่านผล','How to read this study')}</h2>
 <p>{tr('ทดลองเฉพาะกฎราคา ไม่รวมข่าวและสมุดคำสั่ง กฎเดิมใช้ราคาเข้าในตลาดแกว่งตัว จุดหยุด 1.5 ATR เลื่อนจุดหยุดหลัง TP1 และออกที่ TP3','Price rules only, without news or depth. Original uses the range entry, 1.5 ATR stop, trailing after TP1 and TP3 exit.')}</p>
 <p>{tr('แนวรับใช้จุดต่ำสุด 3 ชั่วโมงบวก 0.5 ATR ไม่เกินราคาปิด รอย่อใช้ราคาปิดลบ 0.5 ATR จุดหยุดโครงสร้างอยู่ใต้แนวรับ 0.25 ATR เป้า R คือกำไรต่อความเสี่ยงหลังต้นทุน ณ จุดเข้าที่วางไว้','Support uses the three-hour low plus 0.5 ATR capped at close. Pullback uses close minus 0.5 ATR. Structural stop is 0.25 ATR below support. R uses planned net reward relative to risk.')}</p>
 <p>{tr('เริ่มทุก 4 ชั่วโมง รอราคาเปิดนาทีถัดไปในโซนไม่เกิน 1 ชั่วโมง ถือไม่เกิน 3 ชั่วโมง หักค่าธรรมเนียม 0.10% และราคาคลาดเคลื่อน 0.05% ต่อขา','Every four hours, wait for a qualifying minute open within one hour. Hold up to three hours. Deduct 0.10% fees and 0.05% slippage per side.')}</p></section>
 </main>
}
