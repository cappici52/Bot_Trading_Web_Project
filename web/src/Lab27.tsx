import {useEffect,useState} from 'react'
import {ChartSpline} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Row={total:number;dd:number;fees:number;gross:number;turnover:number;stress:number;curve:number[]
 lower?:number;active?:number;checks?:Record<string,boolean>}
type Panel={symbols:string[];rows:Record<string,Row>;ic:Record<string,{ic:number|null;positive:number|null;n:number}>}
type Report={dev:Panel;blind:Panel;dates:number[];passed:string[];funding:number
 audit?:{n:number;erased:number;flips:number;maxError:number}}

export default function Lab27(){
 const {t,format,language,setLanguage}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [data,set]=useState<Report>()
 const [error,fail]=useState(false)
 const [blind,select]=useState(true)
 const [key,pick]=useState('breadth')
 const [hover,point]=useState<number>()
 useEffect(()=>{
   const c=new AbortController()
   let id=0
   async function load(){
     try{
       const r=await fetch('/api/rotation',{cache:'no-store',signal:c.signal})
       if(!r.ok)throw Error()
       const v=await r.json()
       if(c.signal.aborted)return
       if(v.error)fail(true)
       else if(v.result)set(v.result)
       else id=window.setTimeout(load,3000)
     }catch{if(!c.signal.aborted)fail(true)}
   }
   void load()
   return ()=>{c.abort();clearTimeout(id)}
 },[])
 const panel=blind?data?.blind:data?.dev
 const x=panel?.rows[key]
 const date=(v:number)=>new Date(v).toISOString().slice(0,10)
 const pct=(v?:number|null)=>v==null?'—':format(v*100)+'%'
 const color=(v:number)=>v>0?'h-up':v<0?'h-down':''
 const names:Record<string,string>={strength:tr('แรงส่ง 28 วัน','28-day strength'),breadth:tr('กรองด้วยภาพรวมตลาด','Breadth filter'),
 flow:tr('แรงซื้อ 7 วัน','7-day buy flow'),funding:tr('กรองด้วย Funding','Funding filter'),
 equal:tr('ซื้อถือทั้งกลุ่ม','Equal buy & hold'),btc:tr('ถือ BTC','BTC hold'),cash:tr('เงินสด','Cash')}
 const gates:Record<string,string>={net:tr('สุทธิบวก','Positive net'),stress:tr('บวกเมื่อต้นทุนสูง','Positive under stress'),dd:'DD ≤ 12%',
 equal:tr('ชนะทั้งกลุ่ม','Beats equal hold'),btc:tr('ชนะ BTC','Beats BTC'),interval:tr('ขอบล่างส่วนเกินบวก','Positive excess floor')}
 const keys=Object.keys(names)
 const net=tr('สุทธิ','Net'),before=tr('ก่อนต้นทุน','Gross')
 const heads=(labels:string[])=><thead><tr>{labels.map(v=><th key={v}>{v}</th>)}</tr></thead>
 const i=hover??((data?.dates.length??1)-1)
 const curves=[key,'equal','btc'].filter((k,j,b)=>b.indexOf(k)===j)
 const tones=['#52dfbd','#ffbf57','#89b7ff']
 const max=panel?Math.max(1.1,...curves.flatMap(k=>panel.rows[k].curve))*1.05:1
 const y=(v:number)=>180-170*v/max
 return <main className="workspace hz meta mx-auto">
 <header className="desk-row"><ChartSpline className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 27</span>
 <a href="http://127.0.0.1:8791/">{t('Phase 28 · Research center')} ↗</a>
 <a href="http://127.0.0.1:8789/">{t('Phase 26 · Robustness')} ↗</a>
 <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
 <div className="workspace-header flex-wrap"><div><h1>{t('Phase 27 · Portfolio rotation')}</h1>
 <p>Binance Spot · 2022-01-03 – 2024-06-10 UTC · {tr('ทดสอบย้อนหลังเท่านั้น','Historical research only')}</p></div>
 {data&&<strong className={data.passed.length?'h-up':'gold'}>{tr('ผ่านทั้งสองชุด','Passed both')} {data.passed.length} / 4</strong>}</div>
 {error?<p className="gold" role="alert">{tr('ข้อมูลไม่พร้อม ตรวจ','Unavailable. Check')} data/phase27/service.log</p>:!data||!panel||!x?<p>{tr('กำลังตรวจข้อมูลย้อนหลัง','Checking history')}</p>:<>
 <section className="panel panel-pad">
 <div className="desk-row"><nav className="meta-nav">{[false,true].map(v=><button key={String(v)} aria-pressed={blind===v} onClick={()=>select(v)}>
 {v?tr('10 คู่ที่กันไว้','10 unseen pairs'):tr('50 คู่พัฒนา','50 development pairs')}</button>)}</nav>
 <span className="ms-auto hint">{date(data.dates[i])} UTC</span></div>
 <div className="desk-row">{curves.map((k,j)=><strong key={k} style={{color:tones[j]}}>━ {names[k]} {pct(panel.rows[k].curve[i]-1)}</strong>)}</div>
 <svg role="img" aria-label={tr('ผลตอบแทนสะสมรายสัปดาห์','Weekly cumulative returns')} viewBox="0 0 900 200" width="100%" height="200" preserveAspectRatio="none"
 onPointerMove={e=>{const r=e.currentTarget.getBoundingClientRect();point(Math.round(Math.max(0,Math.min(1,(e.clientX-r.left)/r.width))*(data.dates.length-1)))}}
 onPointerLeave={()=>point(undefined)}>
 {[0,.5,1,1.5,2].filter(v=>v<=max).map(v=><line key={v} x1="0" x2="900" y1={y(v)} y2={y(v)} stroke={v===1?'#64748b':'#233243'} strokeDasharray={v===1?'5 4':undefined}/>)}
 {curves.map((k,j)=><polyline key={k} fill="none" stroke={tones[j]} strokeWidth="2" vectorEffect="non-scaling-stroke" points={panel.rows[k].curve.map((v,l)=>[900*l/(data.dates.length-1),y(v)].join(',')).join(' ')}/>)}
 <line x1={900*i/(data.dates.length-1)} x2={900*i/(data.dates.length-1)} y1="0" y2="180" stroke="#8c9cb0"/>
 </svg>
 <p className="hint">{tr('เส้นประคือทุนเริ่มต้น เลือกแถวเพื่อเทียบกราฟ ต้นทุนต่อฝั่ง 0.15% และทดสอบเพิ่มเป็น 0.225%','Dashed line marks initial capital. Select a row to compare curves. Costs per side are 0.15% and 0.225% under stress.')}</p>
 <div className="table-scroll"><table>{heads([tr('วิธี','Rule'),before,net,tr('ต้นทุนสูง','Stress'),'Max DD',tr('ค่าต้นทุน / ทุนแรก','Costs / initial'),tr('ซื้อขาย / ทุนแรก','Turnover / initial')])}
 <tbody>{keys.map(k=>{const v=panel.rows[k];return v?<tr key={k} className={key===k?'h-selected':''} onClick={()=>pick(k)}>
 <td><button aria-pressed={key===k}>{names[k]}</button></td><td>{pct(v.gross)}</td><td className={color(v.total)}>{pct(v.total)}</td>
 <td>{pct(v.stress)}</td><td>{pct(v.dd)}</td><td>{pct(v.fees)}</td><td>{format(v.turnover)}×</td></tr>:<tr key={k}><td>{names[k]}</td><td colSpan={6}>{tr('ข้อมูลไม่พร้อม','Unavailable')}</td></tr>})}</tbody></table></div>
 {x.checks&&<><div className="desk-row">{Object.entries(x.checks).map(([k,v])=><span key={k} className={v?'h-up':'h-down'}>{v?'✓':'✕'} {gates[k]}</span>)}</div>
 <p className="hint">{tr('สัปดาห์ที่ลงทุน','Invested weeks')} {x.active} / {data.dates.length-1} · {tr('ขอบล่างหลังปรับของผลตอบแทนส่วนเกินเฉลี่ยต่อสัปดาห์เทียบซื้อถือทั้งกลุ่ม','Adjusted lower bound of mean weekly excess vs equal hold')} {pct(x.lower)}</p></>}
 </section>
 <div className="meta-pair">
 <section className="panel panel-pad"><h2>{tr('อันดับสัมพันธ์กับผลสัปดาห์หน้าหรือไม่','Do ranks predict next week?')}</h2>
 <div className="table-scroll"><table>{heads([tr('สัญญาณ','Signal'),'Spearman',tr('สัปดาห์ที่บวก','Positive weeks'),'N'])}
 <tbody>{Object.entries(panel.ic).map(([k,r])=><tr key={k}><td>{names[k]}</td><td>{r.ic?.toFixed(4)??'—'}</td><td>{pct(r.positive)}</td><td>{r.n}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('ค่าใกล้ศูนย์แสดงความสัมพันธ์เชิงอันดับเฉลี่ยต่ำ ทั้งสองกลุ่มใช้ช่วงเวลาเดียวกัน','Near zero indicates weak average rank association. Both panels share dates.')}</p></section>
 <section className="panel panel-pad"><h2>{tr('ตรวจต้นทุนย้อนหลัง Phase 25','Phase 25 cost audit')}</h2>
 {data.audit?<dl className="hz-list">{[[tr('รายการ','Signals'),data.audit.n],[tr('กำไรหายหลังต้นทุน','Gains erased'),data.audit.erased],[tr('เปลี่ยนผลเมื่อคิดแยกสองฝั่ง','Sign changes with per-side fees'),data.audit.flips]].map(([name,n])=><div key={name}><dt>{name}</dt><dd>{n}</dd></div>)}</dl>:<p>—</p>}
 <p className="hint">{tr('เกณฑ์เดิมหัก 0.30% คงที่ เทียบกับคิดตามมูลค่าซื้อและขาย ไม่รวมต้นทุนจริงนอกแบบจำลอง','Flat 0.30% vs costs on purchase and sale notionals. Actual costs can differ.')}</p></section></div>
 <details className="panel panel-pad"><summary>{tr('วิธีทดลองและรายชื่อเหรียญ','Method and universe')} · BTC Funding {data.funding}</summary>
 <p>{tr('เลือกสูงสุด 3 คู่ทุกวันจันทร์จากข้อมูลถึงวันเสาร์ กรองมูลค่าซื้อขายมัธยฐาน 30 วัน ≥ 1 ล้าน USDT ตัวกรองภาพรวมต้องมีคู่บวกเกินครึ่ง ตัวกรอง Funding ใช้อัตราเฉลี่ย 3 รอบ ≤ 0.01% ไม่มีการเทรดอนุพันธ์ ผลย้อนหลังไม่รับประกันผลในอนาคต','Each Monday pick up to three pairs from Saturday or earlier with 30-day median turnover ≥ 1M USDT. Breadth requires a positive majority. Funding uses a three-settlement mean ≤ 0.01%. No derivative orders. Past results do not guarantee future performance.')}</p>
 <p className="hint">{panel.symbols.join(' · ')}</p></details>
 </>}
 </main>
}
