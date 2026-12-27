import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Stats={n:number;opportunities:number;dates:number;wins:number;trade:number|null;net:number|null;stress:number|null}
type Score=Stats&{cash:number|null;edge:number|null;delta:number;halves:(number|null)[];failed:string[]}
type Rules=Record<string,Stats>
type Panel={scores:Record<string,Score>;states:Record<string,Rules>;assets:Record<string,Rules>;coverage:Record<string,number>}
type Report={passed:string[];panels:Record<string,Panel>}

export default function Phase64(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [r,set]=useState<Report|null>()
 const [key,choose]=useState<'first'|'second'>('second')
 const [detail,inspect]=useState('btc')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/filters64.json',{cache:'no-store',signal:c.signal}).then(res=>{
   if(!res.ok)throw Error()
   return res.json()
  }).then(data=>{if(!c.signal.aborted)set(data)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const names:Record<string,string>={all:tr('รับทุกสัญญาณ','All signals'),btc:tr('ข้าม BTC แกว่งตัว','Skip sideways BTC'),adx:'ADX ≥ 25',vol:tr('ผันผวนสูง','High volatility'),combined:tr('ผ่านทั้งสามข้อ','All three filters')}
 const states:Record<string,string>={up:tr('BTC ขาขึ้น','BTC up'),flat:tr('BTC แกว่งตัว','BTC sideways'),down:tr('BTC ขาลง','BTC down')}
 const failures:Record<string,string>={count:tr('อย่างน้อย 50 รายการ','At least 50 trades'),dates:tr('อย่างน้อย 20 วันเข้า','At least 20 entry days'),halves:tr('บวกทั้งสองครึ่ง','Positive in both halves'),cash:tr('ขอบล่างเทียบเงินสดเป็นบวก','Positive lower bound vs cash'),edge:tr('ขอบล่างเทียบกฎเดิมเป็นบวก','Positive lower bound vs original')}
 const value=(x:number|null)=>x==null?'—':<span className={x<0?'text-red-400':'h-up'}>{f(100*x,3)}%</span>
 const panel=r?.panels[key]
 const head=(xs:string[])=><thead><tr>{xs.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const table=(rows:Rules,label:(k:string)=>string)=><div className="table-scroll"><table>
 {head([tr('กลุ่ม','Group'),tr('เข้า / ทั้งหมด','Taken / total'),tr('วันเข้า','Entry days'),tr('ชนะ','Win rate'),tr('สุทธิต่อเทรด','Net per trade'),tr('สุทธิต่อโอกาส','Net per opportunity'),tr('ต่อโอกาส ×1.5','Per opportunity at 1.5× costs')])}
 <tbody>{Object.entries(rows).map(([k,x])=><tr key={k}><td>{label(k)}</td><td>{x.n} / {x.opportunities}</td><td>{x.dates}</td><td>{x.n?f(x.wins/x.n*100,1)+'%':'—'}</td><td>{value(x.trade)}</td><td>{value(x.net)}</td><td>{value(x.stress)}</td></tr>)}</tbody></table></div>
 const slice=(groups:Record<string,Rules>)=>Object.fromEntries(Object.entries(groups).map(([k,g])=>[k,g[detail]]))
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">4H BUY · 64</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('กรองสัญญาณตามสภาพตลาด','Market regime filters')}</h1>
 <p>{tr('จำลองย้อนหลัง Binance Spot · ถือไม่เกิน 8 ชั่วโมง · ไม่มีคำสั่งซื้อขาย','Binance Spot replay · Up to eight hours · No orders')}</p></div></div>
 {!r||!panel?<p>{r===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{tr('ผ่านเกณฑ์ทั้งสองชุด','Passed both panels')} · {r.passed.length}/4 {r.passed.map(k=>names[k]).join(', ')}</h2>
 <div className="meta-nav my-3">{(['first','second'] as const).map(k=><button key={k} aria-pressed={k===key} onClick={()=>choose(k)}>{k==='first'?tr('ชุดแรก · พ.ค.–ส.ค. 2022','First · May–Aug 2022'):tr('ชุดสอง · พ.ย. 2022–ก.พ. 2023','Second · Nov 2022–Feb 2023')}</button>)}</div>
 <p>{Object.keys(panel.coverage).join(' · ')} · {tr('ข้อมูลครบขั้นต่ำ','Minimum coverage')} {f(100*Math.min(...Object.values(panel.coverage)),1)}%</p>
 {table(panel.scores,k=>names[k])}
 <p className="gold">{tr('ต่อโอกาสนับสัญญาณที่ข้ามเป็นผลตอบแทน 0% ต่อเทรดนับเฉพาะที่เข้า ตัวอย่างอาจซ้อนกัน ค่าเฉลี่ยไม่ใช่ผลตอบแทนสะสมของพอร์ต','Skipped signals earn zero per opportunity. Per-trade means count only entries. Examples can overlap. These means are not portfolio returns.')}</p>
 <details><summary>{tr('วิธีกรองและต้นทุน','Filters and costs')}</summary>
 <p>{tr('ข้ามเมื่อผลตอบแทน BTC 7 วันอยู่ในช่วง ±5% ส่วน ADX14 วัดความแรงของแนวโน้มรายเหรียญ ความผันผวนสูงหมายถึงส่วนเบี่ยงเบนมาตรฐานของผลตอบแทน 42 แท่งสูงกว่ามัธยฐานย้อนหลัง 84 แท่งก่อนหน้า','Skip BTC returns within ±5% over seven days. ADX14 measures trend strength per asset. High volatility requires 42-bar return standard deviation above its median over the previous 84 bars.')}</p>
 <p>{tr('ซื้อที่ราคาเปิดถัดจากแท่งปิดต่ำกว่า SMA20 ลบ 2 ส่วนเบี่ยงเบนมาตรฐาน ขายที่ค่าเฉลี่ยเดิม หยุดที่ 1.5 ATR ต้นทุนขาละ 0.15% หรือ 0.225%','Enter at next open after a close below SMA20 minus two standard deviations. Exit at the frozen mean or 1.5 ATR stop. Cost per side 0.15% or 0.225%.')}</p></details></section>
 <section className="panel panel-pad mt-4"><h2>{tr('ความสม่ำเสมอในชุดที่เลือก','Consistency in selected panel')}</h2>
 <div className="table-scroll"><table>{head([tr('ตัวกรอง','Filter'),tr('ครึ่งแรก','First half'),tr('ครึ่งหลัง','Second half'),tr('ขอบล่างเทียบเงินสด','Lower vs cash'),tr('ขอบล่างเทียบกฎเดิม','Lower vs original'),tr('เกณฑ์ที่ไม่ผ่าน','Unmet criteria')])}
 <tbody>{Object.entries(panel.scores).filter(([k])=>k!=='all').map(([k,x])=><tr key={k}><td>{names[k]}</td><td>{value(x.halves[0])}</td><td>{value(x.halves[1])}</td><td>{value(x.cash)}</td><td>{value(x.edge)}</td><td style={{whiteSpace:'normal',minWidth:210}}>{x.failed.map(g=>failures[g]).join(' · ')||tr('ผ่านชุดนี้','Panel passed')}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ครึ่งแรกและครึ่งหลังใช้ต้นทุนปกติ ขอบล่างใช้ต้นทุนเพิ่ม 50% สุ่มซ้ำทีละ 7 วันพร้อมกันทุกเหรียญ 10,000 รอบ ปรับสำหรับ 16 การเปรียบเทียบ','Halves use normal costs. Lower bounds use 50% higher costs and 10,000 joint seven-day block resamples adjusted for 16 comparisons.')}</p></section>
 <section className="panel panel-pad mt-4"><h2>{tr('แยกตามสภาพตลาดและเหรียญ','Explore by regime and asset')}</h2>
 <div className="meta-nav mb-3">{Object.entries(names).map(([k,n])=><button key={k} aria-pressed={detail===k} onClick={()=>inspect(k)}>{n}</button>)}</div>
 {table(slice(panel.states),k=>states[k])}
 {table(slice(panel.assets),k=>k)}
 <p className="hint">{tr('ผลกลุ่มย่อยใช้สำรวจเท่านั้น แต่ละชุดเปลี่ยนทั้งเหรียญและช่วงเวลา','Subgroups are exploratory. Assets and dates both change across panels.')}</p></section>
 </>}</main>
}
