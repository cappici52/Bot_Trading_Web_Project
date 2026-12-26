import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Exit={count:number;net:number;cost:number;erased:number}
type Row={key:string;net:number;count:number;wins:number;cost:number;drawdown:number;sharpe:number|null;stress:number;
 assets:Record<string,number>;regimes:Record<string,{days:number;net:number}>;
 diagnostics:{best:number|null;worst:number|null;reasons:Record<string,Exit>;
 after:Record<string,{count:number;higher:number;mean:number|null}>}}
type Report={rows:Row[];start:number;end:number;bars:number}

export default function Arena38(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report|null>(),[key,pick]=useState('A')
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/arena38',{signal:c.signal,cache:'no-store'}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(d=>{if(!c.signal.aborted)set(d)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const names:Record<string,string>={A:'Paper Desk · 1h',B:'Freqtrade · SampleStrategy',C:'Strategy001 · Community',
 D:'FreqAI · LightGBM',E:tr('ซื้อแล้วถือ','Buy and hold'),F:tr('ยืนยันกลับตัว 2 แท่ง','Two-bar reversal')}
 const labels:Record<string,string>={up:tr('ขาขึ้น','Up'),down:tr('ขาลง','Down'),flat:tr('ออกข้าง','Sideways'),
 reversal:tr('กลับตัว','Reversal'),signal:tr('สัญญาณขาย','Exit signal'),timeout:tr('ครบเวลา','Timeout'),
 target:tr('ถึงเป้า','Target'),end:tr('สิ้นสุดการทดสอบ','End of test'),gap:tr('ขาดช่วง','Gap'),stop:tr('ตัดขาดทุนหรือเลื่อนจุดหยุด','Stop or trailing stop')}
 const pct=(v:number|null,d=2)=>v==null?'—':f(v*100,d)+'%'
 const money=(v:number)=><span className={v<0?'text-red-400':v>0?'h-up':''}>{f(v,2)}</span>
 const head=(a:string[])=><thead><tr>{a.map(x=><th key={x}>{x}</th>)}</tr></thead>
 const row=data?.rows.find(x=>x.key===key)
 const exit=row?.diagnostics
 const date=(t:number)=>new Date(t).toISOString().slice(0,10)
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">RESEARCH · 38</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>Paper Desk × Freqtrade</h1>
 <p>{tr('เปรียบเทียบสัญญาณย้อนหลัง · ไม่มีคำสั่งซื้อขาย','Historical signal comparison · No orders')}</p></div>
 {data&&<span>{date(data.start)} → {date(data.end-1)} UTC</span>}</div>
 {!data||!row||!exit?<p>{data===null?tr('ยังไม่มีผลทดสอบที่สมบูรณ์','Complete report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{tr('จัดอันดับตามกำไรสุทธิ','Ranked by net profit')} · USDT</h2>
 <p>{tr('ทุนทีมละ 10,000 แบ่งเท่ากัน 4 เหรียญ · เลือกชื่อเพื่อดูเหตุผลที่ขาย','10,000 per team across four equal sleeves · Select a name to inspect exits')}</p>
 <div className="table-scroll"><table><style>{'.hz table button[aria-pressed=true]{text-decoration:underline;text-underline-offset:5px;color:#5eead4}'}</style>
 {head(['#',tr('กลยุทธ์','Strategy'),tr('ปิดแล้ว','Closed'),tr('ชนะ','Win rate'),tr('สุทธิ','Net'),tr('ผลตอบแทน','Return'),tr('ลดลงสูงสุด','Max DD'),'Sharpe',tr('ต้นทุน','Costs'),tr('สุทธิเมื่อต้นทุน +50%','Net at +50% costs')])}
 <tbody>{data.rows.map((r,i)=><tr key={r.key}><td>{i+1}</td><td><button aria-pressed={key===r.key} onClick={()=>pick(r.key)}>{r.key} · {names[r.key]}</button></td>
 <td>{r.count}</td><td>{pct(r.count?r.wins/r.count:null)}</td><td>{money(r.net)}</td><td>{pct(r.net/10000)}</td>
 <td>{pct(r.drawdown)}</td><td>{r.sharpe==null?'—':f(r.sharpe,2)}</td><td>{f(r.cost,2)}</td><td>{money(r.stress)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ซื้อแล้วถือปิดเพียง 4 สถานะตอนจบ จึงเทียบอัตราชนะโดยตรงไม่ได้ · ผลย้อนหลังไม่รับประกันกำไร','Hold closes only four positions at the end. Win rates are not directly comparable. Historical results do not guarantee profits.')}</p>
 </section>
 <section className="panel panel-pad">
 <div className="desk-row flex-wrap"><h2>{names[key]}</h2><span className="ms-auto">MFE {pct(exit.best)} · MAE {pct(exit.worst)}</span></div>
 <p className="hint">{tr('เฉลี่ยราคาที่ไปทางกำไรและขาดทุนมากที่สุดระหว่างถือ · ไม่ใช้จุดสูงต่ำในแท่งที่ออก','Mean best and worst price moves while held, excluding exit-bar extremes')}</p>
 <div className="desk-row flex-wrap py-3">{Object.entries(row.assets).map(([s,v])=><span key={s}>{s.slice(0,-4)} {money(v)}</span>)}</div>
 <p>{tr('กำไรตามแนวโน้ม BTC ย้อนหลัง 30 วัน (เกณฑ์ ±5% ไม่รวม 31 วันแรก)','P&L by prior 30-day BTC trend (±5%, first 31 days excluded)')}</p>
 <div className="desk-row flex-wrap py-3">{Object.entries(row.regimes).map(([s,v])=><span key={s}>{labels[s]} ({v.days} {tr('วัน','days')}) {money(v.net)}</span>)}</div>
 <div className="table-scroll"><table>{head([tr('เหตุผลที่ออก','Exit reason'),tr('ครั้ง','Count'),tr('สุทธิ','Net'),tr('ต้นทุน','Costs'),tr('กำไรหายหลังหักต้นทุน (ครั้ง)','Gains erased by costs')])}
 <tbody>{Object.entries(exit.reasons).map(([k,x])=><tr key={k}><td>{labels[k]}</td><td>{x.count}</td><td>{money(x.net)}</td><td>{f(x.cost,2)}</td><td>{x.erased}</td></tr>)}</tbody></table></div>
 {exit.reasons.reversal&&<><h2 className="mt-4">{tr('หลังขายเพราะกลับตัว ราคาสูงขึ้นกี่ครั้ง','How often was price higher after a reversal exit?')}</h2>
 <div className="hz-grid">{Object.entries(exit.after).map(([hour,x])=><div key={hour}><strong>{hour} {tr('ชม.','h')} · {x.higher} / {x.count}</strong>
 <p>{tr('ราคาเปลี่ยนเฉลี่ย','Mean price change')} {pct(x.mean,4)}</p></div>)}</div>
 <p className="hint">{tr('ตัดช่วงข้อมูลขาดออก ราคาหลังขายไม่ใช่ผลกำไรจากการถือต่อ','Excludes incomplete windows. Post-exit moves do not establish the profit from waiting.')}</p></>}
 </section>
 <section className="panel panel-pad"><h2>{tr('วิธีทดสอบและข้อจำกัด','Method and limitations')}</h2>
 <p>{tr('แท่ง Binance Spot 1 ชม. ต่อเหรียญ','Binance Spot hourly bars per asset')} · {f(data.bars,0)} · {tr('ขาด 2 ชม. วันที่ 24 มี.ค. 2023 UTC ไม่มีการเติมราคา','Two hours missing on March 24, 2023 UTC. No interpolation.')}</p>
 <p>{tr('ใช้สัญญาณจากแท่งปิด ซื้อขายที่ราคาเปิดถัดไป หักค่าธรรมเนียม 0.10% และค่าเผื่อสเปรดกับสลิปเพจ 0.05% ต่อขา','Closed signals, next-open trades, 0.10% fee plus 0.05% spread and slippage allowance per side.')}</p>
 <p>{tr('ทดสอบเฉพาะสัญญาณในระบบจำลองเดียวกัน ปรับตัวอย่าง 5 นาทีเป็น 1 ชม. ใช้จุดหยุดและเลื่อน 2% เป้า 4% จำกัด 72 ชม. ยกเว้นโมเดล 6 ชม. และซื้อแล้วถือ','Common simulator, 5m examples adapted to 1h. Stop and trailing 2%, target 4%, 72h cap except 6h for ML. Hold has no barriers.')}</p>
 <p className="hint">{tr('ฝึก FreqAI ม.ค.–มิ.ย. 2022 · ข้อมูลเคยใช้วิจัยมาก่อน ไม่มีการนำผู้ชนะไปเปิดเทรดอัตโนมัติ','FreqAI trained Jan–Jun 2022. Previously researched history. No automatic promotion.')}</p></section>
 </>}
 </main>
}
