import {useEffect,useState} from 'react'
import {useLocale} from './locale'

type Group={n:number;wins:number;gross:number;net:number;cost:number;erased:number}
type Scenario={n:number;net:number;change:number;dd:number;mean:number;ci:number[];folds:number[]}
type Row={
 total:Group;top3:number|null;recovery:{stops:number;observed:number;recovered:number;target:number}
 market:Record<string,Group>;extension:Record<string,Group>;symbols:Record<string,Group>;exits:Record<string,Group>
 scenarios:Record<string,Scenario>
}
type Audit={dev:Record<string,Row>;repeat:Record<string,Row>}

export default function Diagnostics31({repeat}:{repeat:boolean}){
 const {format:f,language}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [report,set]=useState<Audit>()
 const [error,fail]=useState(false)
 const [rule,select]=useState('breakout')
 useEffect(()=>{
   const c=new AbortController()
   fetch('/api/swing/diagnostics',{signal:c.signal,cache:'no-store'})
    .then(r=>{if(!r.ok)throw Error();return r.json()})
    .then(set).catch(()=>{if(!c.signal.aborted)fail(true)})
   return ()=>c.abort()
 },[])
 if(!report)return <section className="panel panel-pad">{error?tr('ตรวจผลซ้ำไม่ได้ กรุณาตรวจคลังข้อมูลและรายงานเดิม','Audit unavailable. Check the original report and archive.'):tr('กำลังตรวจผลย้อนหลัง…','Reconciling trades…')}</section>
 const panel=repeat?report.repeat:report.dev
 const r=panel[rule],a=r.total,b=r.recovery
 const names:Record<string,string>={
  breakout:tr('ทะลุแนวต้าน','Breakout'),trend:tr('ตามแนวโน้ม','Trend'),
  pullback:tr('รอราคาย่อ','Pullback'),reversion:tr('กลับสู่ค่าเฉลี่ย','Mean reversion'),
  up:tr('BTC ขาขึ้น','BTC up'),down:tr('BTC ขาลง','BTC down'),range:tr('BTC ในกรอบ','BTC range'),
  stop:tr('ตัดขาดทุน','Stop'),target:tr('ถึงเป้า','Target'),timeout:tr('ครบกำหนด','Time limit'),
  extended:'≥ 2 ATR',other:'< 2 ATR',wider:tr('ขยายจุดตัดขาดทุนเป็น 2 ATR','Stop at 2 ATR'),
  delay:tr('เลื่อนเข้า 1 วัน','Delay one day'),skipDown:tr('งดเข้าช่วง BTC ขาลง','Skip BTC downtrend')}
 const pct=(v:number|null)=>v===null?'—':f(v*100)+'%'
 const color=(v:number)=>v>0?'h-up':v<0?'h-down':'hint'
 const heads=(items:string[])=><thead><tr>{items.map(x=><th key={x}>{x}</th>)}</tr></thead>
 function group(title:string,rows:Record<string,Group>){
  return <div className="table-scroll"><table>
  {heads([title,tr('เทรด','Trades'),tr('ชนะ','Wins'),tr('ก่อนต้นทุน','Gross'),tr('ต้นทุน','Cost'),tr('สุทธิ','Net')])}
  <tbody>{Object.entries(rows).sort((a,b)=>b[1].net-a[1].net).map(([k,v])=>
   <tr key={k}><td>{names[k]??k}</td><td>{v.n}</td><td>{v.wins}</td><td>{f(v.gross)}</td>
   <td>{f(v.cost)}</td><td className={color(v.net)}>{f(v.net)}</td></tr>)}</tbody>
  </table></div>
 }
 return <section className="panel panel-pad" id="diagnostics">
 <div className="desk-row"><h2>Phase 31.5 · {tr('วิเคราะห์กำไรขาดทุน','Profit and loss analysis')}</h2>
 <span className="tag">{repeat?tr('ตรวจซ้ำ','Repeat'):tr('พัฒนา','Development')}</span></div>
 <div className="desk-row">{Object.keys(panel).map(k=>
  <button key={k} aria-pressed={k===rule} className={'border rounded-md px-3 py-2 '+(rule===k?'h-up bg-teal-950':'border-slate-700')} onClick={()=>select(k)}>{names[k]}</button>)}</div>
 <dl className="hz-list">{[
 [tr('ก่อนหักต้นทุน','Gross'),f(a.gross)],[tr('ต้นทุนจำลอง','Modeled costs'),f(a.cost)],
 [tr('สุทธิ USDT','Net USDT'),f(a.net)],[tr('ชนะหลังต้นทุน','Net wins'),a.wins+' / '+a.n],
 [tr('เทรดที่ต้นทุนลบกำไร','Profits erased'),String(a.erased)],
 [tr('ส่วนแบ่งกำไร 3 คู่แรก','Top 3 share of gains'),pct(r.top3)]
 ].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
 <p className="hint">{tr('หน่วย USDT · ส่วนแบ่งคิดเฉพาะคู่ที่มีกำไรสุทธิ · แต่ละตารางแยกเทรดชุดเดียวกันคนละมุม','USDT · Share uses profitable pairs only. Each table groups the same trades differently.')}</p>
 {group(tr('ตลาดวันส่งสัญญาณ','Signal-day market'),r.market)}
 <p className="hint">{tr('ขาขึ้นและขาลงวัดจาก BTC ปิดเหนือหรือต่ำกว่า SMA 50 เกิน 5%','Up or down when BTC closes more than 5% above or below SMA 50.')}</p>
 {group(tr('ระยะเหนือ EMA 20','Distance above EMA 20'),r.extension)}
 {group(tr('เหตุผลที่ออก','Exit reason'),r.exits)}
 <p className="my-3">{tr('ตัดขาดทุน','Stopped')} {b.stops} · {tr('มีวันเหลือก่อนครบกำหนด','With subsequent days')} {b.observed} · {tr('ปิดกลับถึงราคาเข้า','Closed back at entry or higher')} {b.recovered} · {tr('แตะเป้าเดิม','Touched original target')} {b.target}</p>
 <p className="hint">{tr('นับจากวันถัดไปจนสิ้นสุดระยะถือเดิม ตัวเลขสองกลุ่มหลังอาจซ้ำกัน','From the following day through the original holding limit. Recovery and target counts may overlap.')}</p>
 <details><summary>{tr('ดูผลแยกตามคู่เหรียญ','View by trading pair')}</summary>{group(tr('คู่เหรียญ','Pair'),r.symbols)}</details>
 <h2 className="mt-5">{tr('ถ้าเปลี่ยนทีละกฎ','Change one rule at a time')}</h2>
 <div className="table-scroll"><table>{heads([tr('สมมติฐาน','Scenario'),tr('เทรด','Trades'),tr('สุทธิ','Net'),tr('ผลต่าง (จุด %)','Change (pp)'),'Max DD',tr('ผลต่างรายวัน (bp)','Daily change (bp)'),'95% CI (bp)'])}
 <tbody>{Object.entries(r.scenarios).map(([k,v])=><tr key={k}><td>{names[k]}</td><td>{v.n}</td><td>{pct(v.net)}</td>
 <td className={color(v.change)}>{f(100*v.change)}</td><td>{pct(v.dd)}</td><td>{f(v.mean*10000)}</td>
 <td>{v.ci.map(x=>f(x*10000)).join(' … ')}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ผลต่างเทียบกฎเดิม · 1 bp = 0.01% · หากช่วงความเชื่อมั่นรายวันคร่อมศูนย์ ยังแยกผลดีหรือเสียไม่ได้ชัดเจน การทดลองย้อนหลังนี้ไม่เปลี่ยนกฎอนุมัติ','Compared with the original rule. 1 bp = 0.01%. A daily interval crossing zero leaves the direction uncertain. Exploratory only. Approval rules stay fixed.')}</p>
 </section>
}
