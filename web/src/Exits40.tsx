import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Row={key:string;count:number;wins:number;net:number;costs:number;stress:number;dd:number;
 mean:number|null;avgWin:number|null;avgLoss:number|null;withoutTop3:number|null;assets:Record<string,number>}
type Group={key:string;rows:Row[];weeks:number;delta:number|null;ci:number[][]|null}
type Study={hold:{net:number;dd:number};groups:Group[]}

export default function Exits40(){
 const {language,setLanguage,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Study|null>(),[index,pick]=useState(0)
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/exits40',{signal:c.signal,cache:'no-store'}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(x=>{if(!c.signal.aborted)set(x)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const names:Record<string,string>={desk:'Paper Desk',turtle:'Jesse · Turtle',bands:'Hummingbot · MACD + BB',
  wideFixed:tr('หยุด 2 · เป้าคงที่','Stop 2 · fixed'),tightFixed:tr('หยุด 1 · เป้าคงที่','Stop 1 · fixed'),
  wideTrail:tr('หยุด 2 · เลื่อนตาม','Stop 2 · trailing'),tightTrail:tr('หยุด 1 · เลื่อนตาม','Stop 1 · trailing')}
 const notes:Record<string,string>={
  desk:tr('สัญญาณซื้อรายชั่วโมงจาก Phase 16','Hourly Phase 16 buy signal'),
  turtle:tr('ปิดเหนือจุดสูงสุด 480 ชั่วโมงก่อนหน้า','Close above the high of the previous 480 hours'),
  bands:tr('ปิดต่ำกว่ากรอบล่าง Bollinger 100 แท่ง และ MACD ติดลบแต่ฮิสโตแกรมเป็นบวก','Below the lower 100-bar Bollinger band with negative MACD and positive histogram')}
 const num=(v:number|null)=>v==null?'—':f(v,2)
 const pnl=(v:number|null)=><span className={v==null?'':v<0?'text-red-400':'h-up'}>{num(v)}</span>
 const pct=(v:number)=>f(v*100,2)+'%'
 const head=(labels:string[])=><thead><tr>{labels.map(v=><th key={v}>{v}</th>)}</tr></thead>
 const g=data?.groups[index]
 const rule=tr('กฎขาย (ATR)','Exit (ATR)')
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">RESEARCH · 40</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('ตัดขาดทุนเร็วขึ้นแล้วดีไหม','Does a tighter stop help?')}</h1>
 <p>BTC · ETH · SOL · BNB &nbsp; 2022-07-01 → 2025-07-31 UTC · 1h</p></div>
 <span className="hint">{tr('ย้อนหลัง · ทุนจำลอง 10,000 USDT','Historical · 10,000 USDT simulated')}</span></div>
 {!data||!g?<p>{data===null?tr('ไม่มีรายงานฉบับสมบูรณ์','Complete report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>{tr('เลือกสัญญาณเข้าเพื่อเปรียบเทียบกฎขาย','Select an entry signal to compare exits')}</h2>
 <div className="desk-row flex-wrap py-3">{data.groups.map((v,i)=><button key={v.key} onClick={()=>pick(i)}
 aria-pressed={i===index} className={'border rounded-md px-3 py-2 '+(i===index?'h-up bg-teal-950':'border-slate-700')}>{names[v.key]}</button>)}</div>
 <p>{notes[g.key]} · {f(g.rows[0].count,0)} {tr('เทรดต่อกฎ','trades per rule')} · {g.weeks} {tr('สัปดาห์ที่เข้า','entry weeks')}</p>
 <p className="hint">{tr('ดัดแปลงเฉพาะแนวคิดเข้า ใช้ราคาและจำนวนซื้อเดียวกันทั้ง 4 กฎต่อครั้ง · ATR วัดช่วงแกว่งราคา','Adapted entries. All four exits share each entry price and quantity. ATR measures price range.')}</p>
 <div className="table-scroll"><table>
 {head([rule,tr('ชนะ','Win rate'),tr('ก่อนต้นทุน','Gross'),tr('ต้นทุน','Costs'),tr('สุทธิ','Net'),tr('เฉลี่ยต่อครั้ง','Mean'),tr('ลดลงสูงสุด','Max DD'),tr('สุทธิเมื่อต้นทุน +50%','Net at +50% costs')])}
 <tbody>{g.rows.map(r=><tr key={r.key}><td>{names[r.key]}</td><td>{r.count?pct(r.wins/r.count):'—'}</td><td>{pnl(r.net+r.costs)}</td><td>{num(r.costs)}</td>
 <td>{pnl(r.net)}</td><td>{pnl(r.mean)}</td><td>{pct(r.dd)}</td><td>{pnl(r.stress)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('หน่วย USDT · ซื้อแล้วถือเต็มพอร์ตใช้เป็นข้อมูลประกอบเท่านั้น สัดส่วนลงทุนต่างกัน','USDT · Fully invested hold is contextual only. Exposure differs.')} {pnl(data.hold.net)} · DD {pct(data.hold.dd)}</p>
 </section>
 <section className="panel panel-pad">
 <h2>{tr('เปรียบเทียบกำไรต่อเทรดที่เข้าพร้อมกัน','Paired differences per trade')}</h2>
 <p>{names.tightTrail} − {names.wideFixed} &nbsp; {pnl(g.delta)} USDT</p>
 <p>{tr('ช่วงประมาณการ 95% ของผลต่าง','95% interval for difference')} · {g.ci?g.ci[1].map(num).join(' … '):'—'} USDT</p>
 <p className="hint">{tr('ค่าบวกหมายถึงดีขึ้นจากกฎอ้างอิง แม้ทั้งสองกฎอาจยังขาดทุน ช่วงที่คร่อมศูนย์ยังสรุปทิศทางไม่ได้','Positive means an improvement even if both lose. An interval spanning zero leaves the direction uncertain.')}</p>
 <div className="table-scroll"><table>{head([rule,tr('ชนะเฉลี่ย','Avg win'),tr('แพ้เฉลี่ย','Avg loss'),tr('สุทธิหากตัด 3 กำไรสูงสุด','Net excluding top 3 wins'),'BTC','ETH','SOL','BNB'])}
 <tbody>{g.rows.map(r=><tr key={r.key}><td>{names[r.key]}</td><td>{pnl(r.avgWin)}</td><td>{pnl(r.avgLoss)}</td><td>{pnl(r.withoutTop3)}</td>
 {['BTC','ETH','SOL','BNB'].map(s=><td key={s}>{pnl(r.assets[s+'USDT'])}</td>)}</tr>)}</tbody></table></div>
 </section>
 <section className="panel panel-pad"><h2>{tr('วิธีอ่านผล','How to read the results')}</h2>
 <p>{tr('หยุดที่ 1 หรือ 2 ATR เป้าคงที่ขายที่ +2 ATR ส่วนแบบเลื่อนเริ่มที่ +2 ATR แล้วตามจุดสูงสุดห่าง 2 ATR ในแท่งถัดไป','Stops at 1 or 2 ATR. Fixed exits take +2 ATR. Trailing activates at +2 ATR and follows the peak by 2 ATR from the next bar.')}</p>
 <p>{tr('รอทุกกฎปิดก่อนเริ่มรอบใหม่ในเหรียญเดียวกัน ใช้ทุนตามยอดต่ำสุด หักต้นทุน 0.15% ต่อขา ช่องว่างข้อมูลปิดที่ราคาเปิดถัดไป','Each asset waits for all exits before re-entry. Size uses the lowest reserve. Costs are 0.15% per side. Gaps exit at the next observed open.')}</p>
 <p className="hint">{tr('ใช้ข้อมูลที่เคยวิจัยและจำลองเฉพาะขาซื้อ ไม่ได้วัดผลโปรแกรมต้นฉบับทั้งระบบ ไม่มีการส่งคำสั่งหรือรับประกันกำไร','Exploratory long-only adaptations on reused data. Results cover these rules only. No orders or profit guarantees.')}</p></section>
 </>}
 </main>
}
