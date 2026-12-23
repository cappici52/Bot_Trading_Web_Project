import {useEffect,useState} from 'react'
import {Activity, CircleStop} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'

const names:Record<string,string>={A:'Scalping',B:'Day trading',C:'Intraday',D:'Swing',E:'Position',F:'Buy & hold'}
const frames:Record<string,string>={A:'1m / 5m',B:'5m / 15m',C:'15m / 1h',D:'1h / 4h',E:'4h / 1D',F:'1D'}
type N=number|null
type Stats={count:number;win:N;factor:N;mean:N;interval:number[]|null;dd:number;sharpe:N;fees:number;slippage:number;
  losses:Record<string,number>;regimes:Record<string,{closed:number;wins:number;net:number}>}
type Plan={symbol:string;action:string;reason:string;score:N;bid:number;ask:number;entry?:number;quantity?:number;
  targets?:number[];stop?:number;trail?:number;risk?:number;rr?:number;expires:number;deadline:N;
  context:Record<string,boolean>;support?:number;resistance?:number;rsi?:number;depth?:N}
type Row={role:string;net:N;cash:number;rank:N;equity:N;held:number;blocked:boolean;stats?:Stats;plans:Plan[]}
type Gap={start:number;end:number;moves:Record<string,number>;impact:Record<string,number>|null;possible:Record<string,number>}
type Model={version:number;training:number;trials:number;family:string;device:string;qualified:boolean;cutoff:number;
  test:{count:number;mean:N;stress:N;brier:number;ci:number[]|null};drift:N;observations:number;brier:N;expires:number;estimates:Record<string,number>;
  validation:{family:string;cutoff:number;count:number;mean:N}[]}
type Report={started:N;at:number;coverage:N;fresh:boolean;halted:boolean;workers:Record<string,boolean>;rows:Row[];
  models:Record<string,Model[]>;checks:Record<string,Record<string,Stats&{at:number;net:number}>>;
  history?:{timing?:{days:number;morning:number;noon:number;difference:number};gaps:Gap[]}}
const symbols=['BTCUSDT','ETHUSDT','SOLUSDT']

export default function Horizons(){
  const {t,format,timestamp,language,setLanguage}=useLocale()
  const tr=(th:string,en:string)=>language==='th'?th:en
  const [data,set]=useState<Report>()
  const [role,select]=useState('A')
  const [failed,fail]=useState(false)
  const [busy,act]=useState(false)
  const [now,tick]=useState(Date.now)
  useEffect(()=>{
    let timer:number,disposed=false
    const update=async()=>{
      try{
        const res=await fetch('/api/horizons',{cache:'no-store',signal:AbortSignal.timeout(4500)})
        if(!res.ok)throw Error()
        const r=await res.json()
        if(!disposed){set(r);fail(false)}
      }catch{if(!disposed)fail(true)}
      if(!disposed)timer=window.setTimeout(update,1800)
    }
    void update()
    const clock=window.setInterval(()=>tick(Date.now()),500)
    return ()=>{disposed=true;clearTimeout(timer);clearInterval(clock)}
  },[])
  async function control(){
    act(true)
    try{
      const res=await fetch('/api/horizons/'+(data?.halted?'resume':'halt'),{method:'POST',headers:{'X-Paper-Desk':'phase16'}})
      if(!res.ok)throw Error()
      set(await (await fetch('/api/horizons')).json())
    }catch{fail(true)}finally{act(false)}
  }
  const reasons:Record<string,string>={
    passive:tr('ซื้อแล้วถือ','Buy and hold'),reversal:tr('แนวโน้มกลับลง','Bearish turn'),
    depth:tr('แรงขายในสมุดคำสั่งมากกว่า','Sell depth dominates'),aligned:tr('แนวโน้มและจังหวะสอดคล้องกัน','Aligned trend and entry'),
    mixed:tr('สัญญาณยังไม่ครบ','Mixed signals'),flat:tr('ไม่มีเหรียญให้ขาย','No position to sell'),
    held:tr('ถืออยู่แล้ว','Already held'),pending:tr('รอจับคู่จำลอง','Pending simulated fill'),
    reviewed:tr('ประเมินแท่งนี้แล้ว','Already evaluated'),timeout:tr('ครบเวลาถือ','Holding limit'),
    history:tr('รอแท่งปิด','Awaiting closed bars'),blocked:tr('ไม่ผ่านข้อจำกัดพอร์ต','Account constraints')}
  const ok=!!data&&!failed&&now-data.at<5500
  const fresh=ok&&data?.fresh&&!data.halted
  const row=data?.rows.find(r=>r.role===role)
  const stats=row?.stats
  const pct=(v?:N)=>v==null?'—':format(v,2)+'%'
  const color=(v?:N)=>v==null||v===0?'':v>0?'h-up':'h-down'
  const clock=data?.history?.timing
  const models=data?.models[role]??[]
  const checks=data?.checks[role]??{}
  const metric=(k:string,v:string)=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>
  return <main className="workspace hz mx-auto">
    <header className="desk-row">
      <Activity size={23} className="h-up"/><strong>PAPER DESK</strong>
      <span className="tag">{tr('เงินจำลองเท่านั้น','Paper only')} · Binance Spot</span>
      <a href="http://127.0.0.1:8787/">{t('Phase 24 · Market scanner')} ↗</a>
      <a href="http://127.0.0.1:8786/">{t('Phase 23 · Adaptive allocation')} ↗</a>
      <a href="http://127.0.0.1:8785/">{t('Phase 22 · Portfolio lab')} ↗</a>
      <a href="http://127.0.0.1:8784/">{t('Phase 21 · Strategy comparison')} ↗</a>
      <a href="http://127.0.0.1:8783/">{t('Phase 20 · Trading costs')} ↗</a>
      <a href="http://127.0.0.1:8782/">{t('Phase 19 · Trade diagnostics')} ↗</a>
      <a href="http://127.0.0.1:8781/">{t('Phase 18 · Strategy lab')} ↗</a>
      <a href="http://127.0.0.1:8780/">{t('Phase 17 · Model research')} ↗</a>
      <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button>
      <button className={data?.halted?'h-up':'h-down'} disabled={!data||busy} onClick={control}><CircleStop size={16}/>
        {data?.halted?tr('เริ่มอีกครั้ง','Resume'):tr('หยุดฉุกเฉิน','Emergency stop')} · 16</button>
    </header>
    <div className="workspace-header flex-wrap"><div><h1>{t('Phase 16 · Six portfolios')}</h1>
      <p>{tr('ทุนเริ่มต้นพอร์ตละ','Starting capital each')} 10,000 USDT · {tr('เริ่ม','Started')} {data?.started?timestamp(data.started):'—'}</p></div>
      <div className="text-right"><strong className={fresh?'h-up':'gold'}>{!ok?tr('กำลังเชื่อมต่อ','Connecting'):data?.halted?tr('หยุดแล้ว','Halted'):fresh?tr('ราคาสด','Live'):tr('รอราคาสดครบ 3 เหรียญ','Waiting for all three quotes')}</strong>
        <p>{tr('ความครบถ้วนรายนาที','Minute coverage')} {pct(data?.coverage)}</p></div>
    </div>
    {failed&&<p role="alert" className="h-down">{tr('ติดต่อเซิร์ฟเวอร์ไม่ได้ ตรวจสถานะก่อนส่งคำสั่งซ้ำ','Connection lost. Check status before retrying.')}</p>}
    {data&&Object.entries(data.workers).filter(([,v])=>!v).map(([k])=><p className="gold" key={k}>{tr('กำลังลองใหม่','Retrying')} · {k}</p>)}
    <section className="panel"><div className="desk-row"><h2>{tr('อันดับตามกำไรสุทธิ','Rank by net profit')}</h2>
      <span className="hint">{tr('เลือกพอร์ตเพื่อดูแผน','Select a portfolio for details')} · USDT</span></div>
      <div className="table-scroll"><table><thead><tr>{['#',tr('พอร์ต','Portfolio'),tr('กราฟ','Charts'),tr('มูลค่า','Equity'),tr('กำไรสุทธิ','Net P&L'),
        tr('ผลตอบแทน','Return'),tr('ถืออยู่','Held'),tr('ปิดรอบ','Closed'),tr('ชนะ','Win'),tr('ลดลงสูงสุด','Max DD'),'Sharpe','PF',
        tr('เฉลี่ยต่อรอบ','Expectancy'),tr('ค่าธรรมเนียม + สลิปเพจ','Fees + slip')].map(k=><th key={k}>{k}</th>)}</tr></thead>
        <tbody>{data?.rows.map(r=><tr key={r.role} className={role===r.role?'h-selected':''} onClick={()=>select(r.role)}>
          <td>{fresh?r.rank:'—'}</td><th><button onClick={()=>select(r.role)}>{r.role} · {names[r.role]}</button></th><td>{frames[r.role]}</td>
          <td>{format(fresh?r.equity:null)}</td><td className={fresh?color(r.net):''}>{format(fresh?r.net:null)}</td>
          <td>{pct(fresh&&r.net!=null?r.net/100:null)}</td><td>{r.held}</td><td>{r.stats?.count??'—'}</td><td>{pct(r.stats?.win)}</td>
          <td>{pct(r.stats?.dd)}</td><td>{format(r.stats?.sharpe)}</td><td>{format(r.stats?.factor)}</td>
          <td>{format(r.stats?.mean)}</td><td>{format(r.stats?r.stats.fees+r.stats.slippage:null)}</td></tr>)}</tbody>
      </table></div>
    </section>
    <section><div className="desk-row"><h2>{role} · {names[role]}</h2>
      <span>{tr('เงินสด','Cash')} {format(row?.cash)} USDT</span>
      <span className="hint">{tr('ช่วงเชื่อมั่น 95% ต่อรอบ','95% per round')} {stats?.interval?.map(n=>format(n)).join(' … ')??'—'}</span>
      {row?.blocked&&<strong className="h-down">{tr('จำกัดความเสี่ยง','Risk blocked')}</strong>}</div>
      <div className="hz-grid">{symbols.map(s=>{
        const p=fresh?row?.plans.find(a=>a.symbol===s&&a.expires>now):null
        return <article key={s} className="panel panel-pad"><div className="desk-row"><h2>{s}</h2>
          <strong className={p?.action==='SELL'?'h-down':p?.action==='BUY'?'h-up':'gold'}>{p?.action??'—'}</strong>
          <span className="hint ms-auto">{tr('คะแนน','Score')} {p?.score??'—'}</span></div>
          {!p?<p className="hint">{tr('รอข้อมูลครบและราคาสด','Waiting for complete data and live quotes')}</p>:<>
          <p>{reasons[p.reason]??p.reason}</p>
          {models[0]?.qualified&&models[0].expires>now&&models[0].estimates[s]!=null&&<p>{tr('โอกาสผลบวกจากแบบจำลองวิจัย','Research probability of positive outcome')} {pct(100*models[0].estimates[s])}</p>}
          <dl className="hz-list">{metric('Bid / Ask',format(p.bid)+' / '+format(p.ask))}
            {metric(tr('ราคาเข้า','Entry'),format(p.entry))}{metric(tr('จำนวน','Quantity'),format(p.quantity,6))}
            {metric('SL / Trail',format(p.stop)+' / '+format(p.trail))}{metric('Risk USDT / R:R',format(p.risk)+' / '+(p.rr?'1:'+format(p.rr,0):'—'))}
            {metric('TP1 / TP2 / TP3',p.targets?.map(n=>format(n)).join(' / ')??'—')}
            {metric(tr('รับ / ต้าน','Support / resistance'),format(p.support)+' / '+format(p.resistance))}
            {metric('RSI / Depth',format(p.rsi,1)+' / '+pct(p.depth))}
            {metric(tr('ราคาใช้ได้ถึง','Quote expires'),timestamp(p.expires).split(' ').pop()??'—')}
            {p.deadline&&metric(tr('ครบเวลาถือ','Time exit'),timestamp(p.deadline))}
          </dl><div className="flex flex-wrap gap-3">{Object.entries(p.context).map(([k,v])=><span key={k} className={v?'h-up':'h-down'}>{frames[k].split(' ')[0]} {v?'↑':'↓'}</span>)}</div></>}
        </article>})}</div>
      <p className="hint mt-2">{tr('คะแนนเป็นการนับเงื่อนไขทางเทคนิค ไม่ใช่โอกาสชนะ ระบบใช้ TP2 ส่วน TP1 และ TP3 ใช้เทียบระยะ ความเสี่ยงก่อนต้นทุนและช่องว่างราคา','Score counts technical conditions. TP2 is the exit, TP1 and TP3 are references. Risk excludes costs and gaps.')}</p>
    </section>
    <section className="panel panel-pad"><h2>{tr('ผลประเมินสะสม','Cumulative milestones')} · {role}</h2>
      <div className="flex flex-wrap gap-2 my-3">{['D7','D14','D30','D60','D90','T30','T50','T100','T200'].map(k=>
        <span className={checks[k]?'tag h-up':'tag'} key={k}>{k} {checks[k]?'✓':'…'}</span>)}</div>
      <p className="hint">{tr('D นับวันนับจากเริ่มทดลอง · T นับรอบที่ขายหมด · แสดงช่วงเชื่อมั่นเมื่อปิดอย่างน้อย 30 รอบ','D counts elapsed days · T counts full exits · Intervals start at 30 closed rounds')}</p>
      {Object.entries(checks).map(([k,v])=><p key={k}>{k} · {timestamp(v.at)} · {format(v.net)} USDT · DD {pct(v.dd)} · {v.count} {tr('รอบ','rounds')} · {pct(v.win)}</p>)}
      <div className="hz-list">{Object.entries(stats?.regimes??{}).map(([k,v])=><span key={k}>{k} · {v.wins}/{v.closed} · {format(v.net)} USDT</span>)}</div>
      <p>{tr('รายการขายขาดทุนตามสาเหตุ','Losing fills by exit reason')} · {Object.entries(stats?.losses??{}).map(([k,n])=>(reasons[k]??t(k))+' × '+n).join(' · ')||'—'}</p>
    </section>
    {role!=='F'&&<section className="panel panel-pad"><h2>{tr('ห้องทดลองโมเดล','Model research')} · {role}</h2>
      <p className="hint">{tr('พอร์ตใช้กฎเทคนิค โมเดลทำนายแยกก่อนรู้ผล ไม่มีการเปลี่ยนกลยุทธ์อัตโนมัติ','Portfolios follow technical rules. Forecasts are recorded separately with no automatic promotion.')}</p>
      {!models.length&&<p>{tr('รอข้อมูลฝึกโมเดล','Awaiting training data')}</p>}
      {models.map(m=><article className="mt-4" key={m.version}>
        <strong>v{m.version} · {m.family} · {m.device.toUpperCase()} · {m.training} {tr('ตัวอย่างฝึก','training samples')}</strong>
        <span className={m.qualified?'h-up':'gold'}> · {m.qualified?tr('ผ่านรอบวิจัย','Research qualified'):tr('ยังไม่ผ่านเกณฑ์','Not qualified')}</span>
        <dl className="hz-list">
          {metric(tr('จำนวนครั้งที่ลอง','Trials'),String(m.trials))}{metric(tr('เกณฑ์','Threshold'),pct(m.cutoff*100))}
          {metric(tr('รอบทดสอบ','Test trades'),String(m.test.count))}{metric(tr('เฉลี่ยสุทธิต่อรอบ','Mean net per trade'),pct(m.test.mean))}
          {metric(tr('เพิ่มต้นทุน','Stress'),pct(m.test.stress))}{metric('95% CI',m.test.ci?.map(pct).join(' … ')??'—')}
          {metric('Brier · Test',format(m.test.brier,3))}{metric(tr('ผลที่รู้แล้ว','Mature forecasts'),String(m.observations))}
          {metric('Brier · Forward',format(m.brier,3))}{metric(tr('การเปลี่ยนของข้อมูล · σ','Feature drift · σ'),format(m.drift,2))}
        </dl>
        {(m.drift??0)>1&&<p className="gold">{tr('ค่าเฉลี่ยตัวแปรเปลี่ยนเกิน 1 ส่วนเบี่ยงเบนมาตรฐาน','Feature mean shifted by over one standard deviation')}</p>}
        <details><summary>{tr('เทียบโมเดลในชุดตรวจสอบ','Validation results')}</summary>
          {m.validation.map(c=><p key={c.family+c.cutoff}>{c.family} · {pct(c.cutoff*100)} · {c.count} {tr('รอบ','trades')} · {pct(c.mean)}</p>)}</details>
      </article>)}
    </section>}
    <section className="panel panel-pad"><h2>{tr('วิเคราะห์ย้อนหลังเท่านั้น · เวลาไทย','Historical analysis only · Bangkok')}</h2>
      <dl className="hz-list">{metric(tr('วันเปรียบเทียบ','Matched days'),String(clock?.days??'—'))}{metric('08:00',pct(clock?.morning))}
        {metric('12:00',pct(clock?.noon))}{metric(tr('ผลต่างเป็นจุดเปอร์เซ็นต์','Difference in pp'),format(clock?.difference))}</dl>
      <p className="hint">{tr('เทียบกฎจัดสรรตามแนวโน้ม BTC ที่ราคาเปิดรายชั่วโมงหลังหักต้นทุน แยกจากผลสดและการทดลอง 90 วัน','BTC allocation replay at hourly opens after costs. Separate from the live portfolios and 90-day study.')}</p>
      <details><summary>{tr('ช่วงขาดและผลกระทบต่อสถานะเดิม','Gaps and estimated impact on held positions')} ({data?.history?.gaps.length??'—'})</summary>
        {data?.history?.gaps.map(g=><p key={g.start}>{timestamp(g.start)} – {timestamp(g.end)} · {symbols.map(s=>s+' '+pct(g.moves[s])).join(' · ')} · {role} {format(g.impact?.[role])} USDT · {tr('จังหวะซื้อโดยประมาณก่อนตรวจสมุดคำสั่ง','Potential buys before depth checks')} {g.possible[role]??'—'}</p>)}</details>
    </section>
    <a href="http://127.0.0.1:8778/#phase15">← {t('Phase 15 · 90 days')}</a>
  </main>
}
