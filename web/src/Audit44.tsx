import {useEffect,useState} from 'react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Account={name:string;fills?:number;fees?:number;friction?:number;realized?:number;delta?:number;ok:boolean;issues:Record<string,number>}
type Panel={key:string;weeks:number;changed:number;checks:{ok:boolean;error:number;feeError:number;savedError:number}[];
 timing:{n:number;means:Record<string,number>|null;better:Record<string,number>|null}}
type Audit={at:number;ok:boolean;accounts:Account[];panels:Panel[];rotation:{net:number;dd:number;fees:number}[]}

export default function Audit44(){
 const {language,setLanguage,format:f,timestamp:time}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Audit|null>()
 useEffect(()=>{
  const c=new AbortController()
  fetch('/api/audit44',{cache:'no-store',signal:c.signal}).then(r=>{
   if(!r.ok)throw Error()
   return r.json()
  }).then(x=>{if(!c.signal.aborted)set(x)}).catch(()=>{if(!c.signal.aborted)set(null)})
  return ()=>c.abort()
 },[])
 const labels:Record<string,string>={assets:tr('กลุ่มใหม่ · ช่วงก่อน','New · earlier'),time:tr('กลุ่มเดิม · ช่วงหลัง','Familiar · later'),both:tr('กลุ่มใหม่ · ช่วงหลัง','New · later'),
 base:tr('จังหวะเดิม','Original'),btc:tr('ถือ BTC แทน','BTC instead'),sooner:tr('เข้าเร็ว 1 วัน','Enter 1 day earlier'),delay:tr('เข้าช้า 1 วัน','Enter 1 day later'),early:tr('ออกเร็ว 1 วัน','Exit 1 day earlier'),late:tr('ออกช้า 1 วัน','Exit 1 day later')}
 const sets=[tr('เดิม 40','Original 40'),tr('เดิม 10 + BTC','Familiar 10 + BTC'),tr('เดิม 10 + BTC','Familiar 10 + BTC'),tr('ใหม่ 10 + BTC','New 10 + BTC')]
 const head=(xs:string[])=><thead><tr>{xs.map(s=><th key={s}>{s}</th>)}</tr></thead>
 const pct=(x:number)=><span className={x<0?'text-red-400':'h-up'}>{f(100*x,2)}%</span>
 const num=(v?:number)=>v==null?'—':f(v,2)
 const checks=data?.panels.flatMap(p=>p.checks)??[]
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><strong>PAPER DESK</strong><span className="tag">AUDIT · 44</span>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{tr('ตรวจสอบระบบ','System audit')}</h1>
 <p>{tr('ภาพ ณ เวลาตรวจ · ไม่มีคำสั่งซื้อขาย','Audit snapshot · No orders')} {data&&time(data.at)}</p></div>
 {data&&<strong className={data.ok?'h-up':'gold'}>{data.ok?tr('ตัวเลขที่ตรวจตรงกัน','Checked values agree'):tr('พบข้อแตกต่าง','Review required')}</strong>}</div>
 {!data?<p>{data===null?tr('รายงานไม่พร้อม','Report unavailable'):'…'}</p>:<>
 <section className="panel panel-pad">
 <h2>Phase 43 · Backtrader 1.9.78.123</h2>
 <p>{checks.filter(r=>r.ok).length} / {checks.length} · {tr('เปรียบเทียบยอดพอร์ตรายวันและต้นทุน 5 วิธี × 2 ระดับต้นทุน × 3 ชุด','Daily equity and costs across 5 policies × 2 rates × 3 panels')}</p>
 <p>{tr('ยอดต่างสูงสุด USDT','Max difference USDT')} {Math.max(...checks.map(r=>Math.max(r.error,r.feeError,r.savedError))).toExponential(2)} · {tr('สัญญาณเปลี่ยนเมื่อตัดอนาคตออก','Changed with future removed')} {data.panels.reduce((n,p)=>n+p.changed,0)} / {data.panels.reduce((n,p)=>n+p.weeks,0)}</p>
 <p className="hint">{tr('ใช้ราคาและเป้าหมายเดียวกัน ตรวจการคำนวณบัญชี ไม่ยืนยันกำไรหรือการจับคู่ในตลาดจริง','Same prices and targets. This checks accounting only. Live fills and profits remain unverified.')}</p>
 </section>
 <section className="panel panel-pad">
 <h2>Phase 41–42 · Top 2 {tr('รายสัปดาห์','weekly')}</h2>
 <div className="table-scroll"><table>{head([tr('ชุดเหรียญ','Universe'),'UTC',tr('สุทธิ','Net'),tr('ลดลงสูงสุด','Max DD'),tr('ต้นทุน USDT','Costs USDT')])}
 <tbody>{data.rotation.map((r,i)=><tr key={i}><td>{sets[i]}</td><td>{i<2?'2021-11 → 2024-06':'2024-07 → 2025-07'}</td><td>{pct(r.net)}</td><td>{f(100*r.dd,2)}%</td><td>{num(r.fees)}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('เทียบสองแถวแรกเพื่อดูผลของรายชื่อเหรียญ แถวกลางใช้เหรียญเดียวกันแต่ระยะเวลาต่างกัน ผลตอบแทนสะสมไม่ใช่รายปี','First two rows vary the universe. Middle rows use the same basket over unequal durations. Returns are cumulative.')}</p></section>
 <section className="panel panel-pad">
 <h2>{tr('จังหวะเข้าออก Altcoin · เฉลี่ยต่อรอบ','Altcoin timing · Mean per episode')}</h2>
 <div className="table-scroll"><table>{head([tr('เงื่อนไข','Scenario'),...data.panels.map(p=>labels[p.key]+' (n='+p.timing.n+')')])}
 <tbody>{['base','sooner','delay','early','late','btc'].map(k=><tr key={k}><td>{labels[k]}</td>{data.panels.map(p=><td key={p.key}>{p.timing.means?pct(p.timing.means[k]):'—'} {k!=='base'&&p.timing.better&&<small>({p.timing.better[k]}/{p.timing.n})</small>}</td>)}</tr>)}</tbody></table></div>
 <p className="hint">{tr('วงเล็บคือจำนวนครั้งที่ดีกว่าจังหวะเดิม ทดลองแยกทีละรอบ 7 วัน หัก 0.15% ต่อขา การเข้าเร็วสมมติว่าซื้อได้ทันทีหลังแท่งปิด ชุดช่วงหลังซ้อนกันและข้อมูลน้อย','Parentheses count improvements over the original. Separate 7-day episodes at 0.15% per side. Early entry assumes immediate execution after close. Small samples and overlapping dates.')}</p></section>
 <section className="panel panel-pad"><h2>{tr('ตรวจบัญชีจำลอง','Paper ledgers')} · {data.accounts.filter(a=>a.ok).length} / {data.accounts.length}</h2>
 <p>{tr('จำนวนรายการจับคู่','Fills')} {data.accounts.reduce((n,a)=>n+(a.fills??0),0)} · USDT</p>
 <div className="table-scroll" style={{maxHeight:360}}><table>{head([tr('บัญชี','Account'),tr('รายการ','Fills'),tr('ค่าธรรมเนียม','Fees'),tr('ส่วนต่างราคาจับคู่','Slippage'),tr('กำไรที่รับรู้','Realized'),tr('เงินสดต่าง','Cash gap'),tr('ผล','Status')])}
 <tbody>{data.accounts.map(a=><tr key={a.name}><td>{a.name}</td><td>{a.fills??'—'}</td><td>{num(a.fees)}</td><td>{num(a.friction)}</td><td>{num(a.realized)}</td><td>{a.delta==null?'—':f(a.delta,8)}</td><td>{a.ok?'✓':Object.keys(a.issues).join(', ')}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ส่วนต่างราคารวมอยู่ในราคาจับคู่แล้ว ไม่หักซ้ำ บัญชีที่ยังไม่มีรายการตรวจได้เฉพาะยอด','Slippage is embedded in fills. Empty accounts allow balance checks only.')}</p></section>
 </>}
 </main>
}
