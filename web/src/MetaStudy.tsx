import {useEffect,useState} from 'react'
import {FlaskConical,CheckCircle2, MinusCircle} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

const roles:Record<string,string>={A:'Scalping',B:'Day trading',C:'Intraday',D:'Swing',E:'Position'}
type Stats={count:number;net:number;mean:number|null;pf:number|null;sharpe:number|null;dd:number;costs:number;win:number|null}
type Trial={family:string;q:number;trades:number;folds:Stats[];stress:number}
type Group={count:number;mean:number}
type Study={choices:Trial[];result:Stats;base:Stats;policies:Record<string,Stats>;top:Record<string,string[]>;
  devices:Record<string,string>;training:number;seconds:number;threshold:number;breakeven:number;checks:Record<string,boolean>;
  qualified:boolean;start:number;end:number;eligible:number;ci:number[]|null;edge:number|null;reasons:Record<string,number>;
  groups:Record<string,Record<string,Group>>;classification:{accuracy:number;brier:number;positive:number;baseline_brier:number;bins:number[][]}}
type ResponseData={reports:Record<string,Study>;previous:Record<string,Study|null>;bars:number|null;archive?:{files:number;gaps:number;end:string};
  hardware?:Record<string,{cpu:number;gpu?:number|null;chosen:string}>;depth:{symbol:string;samples:number;last:number}[];
  pilot:Record<string,{version:number;test:Group}|null>}

export default function MetaStudy(){
  const {language,setLanguage,t,format,timestamp}=useLocale()
  const tr=(th:string,en:string)=>language==='th'?th:en
  const [data,set]=useState<ResponseData>()
  const [role,select]=useState('A')
  const [group,choose]=useState('regime')
  const [error,fail]=useState(false)
  useEffect(()=>{
    let disposed=false
    async function read(){
      try {
        const response=await fetch('/api/meta',{cache:'no-store',signal:AbortSignal.timeout(5000)})
        if(!response.ok)throw Error()
        const r=await response.json()
        if(!disposed){set(r);fail(false)}
      } catch {if(!disposed)fail(true)}
    }
    void read()
    const timer=window.setInterval(read,15000)
    return ()=>{disposed=true;clearInterval(timer)}
  },[])
  const r=data?.reports[role],prior=data?.previous[role],pilot=data?.pilot[role]
  const selected=r?.choices[0]
  const pct=(n?:number|null,d=2)=>n==null?'—':format(n,d)+'%'
  const tone=(n?:number|null)=>n==null?'':n>0?'h-up':n<0?'h-down':''
  const labels:Record<string,string>={
    trades:tr('ปิดอย่างน้อย 100 เทรด','At least 100 trades'),profit:'Profit factor > 1.3',drawdown:'Drawdown < 10%',
    sharpe:'Sharpe > 1',expectancy:tr('ขอบล่างกำไรเฉลี่ย 95% เป็นบวก','Positive lower 95% bound'),
    costs:tr('กำไรหลังเพิ่มต้นทุน','Profitable under higher costs'),base:tr('ชนะกฎเดิมหลังปรับจำนวนครั้งที่ลอง','Adjusted edge over rules'),
    calibration:tr('Brier ต่ำกว่าการใช้ค่าคงที่','Brier below constant prediction'),
    validation:tr('บวกอย่างน้อย 2 ช่วงและผ่านต้นทุนเพิ่ม','Two positive folds and positive stress total'),
    precision:tr('จำนวนการสุ่มซ้ำเพียงพอ','Adequate bootstrap resolution'),
    fixed:tr('ระยะคงที่','Fixed'),atr:tr('ปรับตาม ATR','ATR based'),zones:tr('แนวรับและต้าน','Price zones'),scale:tr('แบ่งขาย 3 ระดับ','Three targets'),
    time:tr('ครบเวลา','Time exit'),stop:tr('ตัดขาดทุน','Stop'),trail:tr('จุดเลื่อนตามราคา','Trail'),reversal:tr('แนวโน้มกลับตัว','Reversal'),
    target:tr('เป้าราคา','Target'),regime:tr('ภาวะตลาด','Regime'),asset:tr('เหรียญ','Asset'),hour:tr('ชั่วโมงไทย','Bangkok hour'),
    '1.0':tr('ขาขึ้น','Uptrend'),'-1.0':tr('ขาลง','Downtrend'),'0.0':tr('แกว่งแคบ','Range')}
  const item=(key:string,value:string,cls='')=><div key={key}><dt>{key}</dt><dd className={cls}>{value}</dd></div>
  const heads=(arr:string[])=><thead><tr>{arr.map(k=><th key={k}>{k}</th>)}</tr></thead>
  const mean=tr('สุทธิ/เทรด','Net/trade'), trades=tr('เทรด','Trades'), win=tr('ชนะ','Win rate')
  const date=(ms:number)=>new Date(ms).toISOString().slice(0,10)
  const qualified=Object.values(data?.reports??{}).filter(v=>v.qualified).length
  return <main className="workspace hz meta mx-auto">
    <header className="desk-row"><FlaskConical size={24} className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 17</span>
      <a href="http://127.0.0.1:8787/">{t('Phase 24 · Market scanner')} ↗</a>
      <a href="http://127.0.0.1:8786/">{t('Phase 23 · Adaptive allocation')} ↗</a>
      <a href="http://127.0.0.1:8785/">{t('Phase 22 · Portfolio lab')} ↗</a>
      <a href="http://127.0.0.1:8784/">{t('Phase 21 · Strategy comparison')} ↗</a>
      <a href="http://127.0.0.1:8783/">{t('Phase 20 · Trading costs')} ↗</a>
      <a href="http://127.0.0.1:8782/">{t('Phase 19 · Trade diagnostics')} ↗</a>
      <a href="http://127.0.0.1:8781/">{t('Phase 18 · Strategy lab')} ↗</a>
      <a href="http://127.0.0.1:8779/">{t('Phase 16 · Six portfolios')} ↗</a>
      <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
    <div className="workspace-header flex-wrap"><div><h1>{t('Phase 17 · Model research')}</h1>
      <p>{tr('ทดสอบการกรองจังหวะซื้อด้วยข้อมูลย้อนหลัง · ไม่มีคำสั่งซื้อขาย','Historical entry filtering · No order execution')}</p></div>
      <div className="meta-total"><strong>{qualified} / {Object.keys(data?.reports??{}).length}</strong> {tr('ผ่านเกณฑ์','qualified')}</div></div>
    {error&&<p role="alert" className="h-down">{tr('ขาดการเชื่อมต่อ ข้อมูลอาจเก่า','Disconnected. Results may be stale.')}</p>}
    <section className="panel">
      <div className="desk-row"><h2>{tr('ผลทดสอบหลังเลือกโมเดล','Frozen test results')}</h2>
        <span className="hint ms-auto">Binance Spot · {format(data?.bars,0)} {tr('แท่งต้นทาง','source bars')} · {data?.archive?.gaps??'—'} {tr('แท่งขาด','missing')}</span></div>
      <div className="table-scroll"><table>{heads([tr('รูปแบบ','Style'),tr('โมเดล','Model'),tr('ชุดฝึก','Train'),trades,win,mean,'PF','Sharpe','Max DD',tr('ผล','Verdict')])}
        <tbody>{Object.entries(roles).map(([k,title])=>{
          const report=data?.reports[k],v=report?.result
          return <tr key={k} className={role===k?'h-selected':''} onClick={()=>select(k)}>
            <th><button onClick={()=>select(k)}>{k} · {title}</button></th><td>{report?.choices[0].family??'—'}</td>
            <td>{format(report?.training,0)}</td><td>{format(v?.count,0)}</td><td>{pct(v?.win,1)}</td>
            <td className={tone(v?.mean)}>{pct(v?.mean,3)}</td><td>{format(v?.pf)}</td><td>{format(v?.sharpe)}</td><td>{pct(v?.dd)}</td>
            <td className={report?.qualified?'h-up':'gold'}>{!report?tr('รอผล','Pending'):report.qualified?tr('ผ่าน','Qualified'):tr('ยังไม่ผ่าน','Not qualified')}</td>
          </tr>})}</tbody></table></div>
    </section>
    <nav className="meta-nav">{Object.entries(roles).map(([k,title])=><button key={k} aria-pressed={role===k} onClick={()=>select(k)}>{k} · {title}</button>)}</nav>
    {r&&selected?<><div className="meta-pair">
      <section className="panel panel-pad">
        <h2>{roles[role]} · {selected.family}</h2>
        <p className="hint">{date(r.start)} → {date(r.end)} UTC · {format(r.eligible,0)} {tr('จังหวะซื้อที่ประเมิน','evaluated setups')}</p>
        <dl className="hz-list">
          {item(tr('ความแม่นยำที่เกณฑ์ 50%','Accuracy at 50%'),pct(r.classification.accuracy))}
          {item(tr('หากทายว่าไม่กำไรทุกครั้ง','Always nonpositive'),pct(100-r.classification.positive))}
          {item(tr('สัดส่วนผลบวก','Positive labels'),pct(r.classification.positive))}
          {item(tr('เกณฑ์คัดกรองจริง','Selected cutoff'),pct(r.threshold*100))}
          {item(tr('จุดคุ้มทุนโดยประมาณ','Estimated breakeven'),pct(r.breakeven*100))}
          {item('Brier / baseline',format(r.classification.brier,4)+' / '+format(r.classification.baseline_brier,4))}
          {item(tr('เวลาฝึกรอบสุดท้าย','Final fit'),format(r.seconds)+' s')}
          {item('95% CI',r.ci?.map(n=>pct(n,3)).join(' … ')??'—')}
          {item(tr('กฎเดิมต่อเทรด','Rules per trade'),pct(r.base.mean,3))}
          {item(tr('รวมหลังเพิ่มต้นทุน¹','Stress total¹'),pct(r.result.costs),tone(r.result.costs))}
        </dl>
        {r.classification.accuracy<=100-r.classification.positive+1e-8&&<p className="gold mb-3">{tr('ที่เกณฑ์ 50% ความแม่นยำไม่ชนะการทายว่าไม่กำไรทุกครั้ง','At 50%, accuracy does not beat always predicting a nonpositive outcome.')}</p>}
        {r.threshold<r.breakeven&&<p className="gold mb-3">{tr('เกณฑ์ที่ทดสอบต่ำกว่าจุดคุ้มทุนโดยประมาณ ใช้ประเมินงานวิจัยเท่านั้น','Research cutoff is below estimated breakeven. No trades are placed.')}</p>}
        <p className="hint">{tr('ตัวแปรสำคัญจากชุดฝึก','Leading training features')}</p>
        <div className="flex flex-wrap gap-2 my-2">{r.top[selected.family].map(n=><span className="tag" key={n}>{n}</span>)}</div>
        {pilot&&<p className="hint">Phase 16 v{pilot.version} · {pilot.test.count} {trades} · {pct(pilot.test.mean,3)} · {tr('ชุดทดสอบและกฎต่างกัน','Different sample and rules')}</p>}
        {prior&&<p>{tr('รอบก่อน','Previous run')} · {date(prior.end)} · {pct(prior.result.mean,3)}</p>}
      </section>
      <section className="panel panel-pad"><h2>{tr('เหตุผลที่ผ่านหรือยังไม่ผ่าน','Qualification checks')}</h2>
        <div className="meta-check">{Object.entries(r.checks).map(([k,v])=><p key={k}>{v?<CheckCircle2 className="h-up" size={16}/>:<MinusCircle className="h-down" size={16}/>}{labels[k]}</p>)}</div>
      </section></div>
      <div className="meta-pair"><section className="panel panel-pad">
        <h2>{tr('กำไรเฉลี่ยต่อเทรด','Mean net per trade')}</h2>
        <nav className="meta-nav my-3">{Object.keys(r.groups).map(k=><button key={k} aria-pressed={group===k} onClick={()=>choose(k)}>{labels[k]}</button>)}</nav>
        <div className="meta-groups">{Object.entries(r.groups[group]).map(([k,v])=><div key={k}>
          <span>{group==='hour'?k.padStart(2,'0')+':00':labels[k]??k}</span><span>{v.count} {trades}</span><b className={tone(v.mean)}>{pct(v.mean,3)}</b></div>)}</div>
        <p className="hint mt-3">{tr('เทรดที่ไม่กำไรแยกตามเหตุผลที่ออก','Nonwinning trades by exit reason')}</p>
        <dl className="hz-list">{Object.entries(r.reasons).map(([k,v])=>item(labels[k]??k,format(v,0)))}</dl>
      </section>
      <section className="panel panel-pad"><h2>{tr('ตรวจความน่าจะเป็น','Probability calibration')}</h2>
        <div className="table-scroll"><table>{heads([tr('ตัวอย่าง','Samples'),tr('ทำนายบวก','Predicted'),tr('บวกจริง','Observed')])}
          <tbody>{r.classification.bins.map(([n,p,w],i)=><tr key={i}><td>{format(n,0)}</td><td>{pct(p*100)}</td><td>{pct(w*100)}</td></tr>)}</tbody></table></div>
        <p className="hint mt-3">{tr('ความแม่นยำนับทุกจังหวะที่เสนอ ส่วนอัตราชนะนับเฉพาะเทรดที่ถูกเลือกและไม่ซ้อนกัน ค่า Brier ยิ่งน้อยยิ่งดี','Accuracy includes all proposals. Win rate uses accepted non-overlapping trades. Lower Brier is better.')}</p>
      </section></div>
      <section className="panel panel-pad"><h2>{tr('เปรียบเทียบวิธีออก · ชุดพัฒนา','Exit policies · Development only')}</h2>
        <div className="table-scroll"><table>{heads([tr('วิธีออก','Policy'),trades,win,mean,'PF','Max DD¹'])}
          <tbody>{Object.entries(r.policies).map(([k,v])=><tr key={k}><th>{labels[k]}</th><td>{format(v.count,0)}</td>
            <td>{pct(v.win)}</td><td className={tone(v.mean)}>{pct(v.mean,3)}</td><td>{format(v.pf)}</td><td>{pct(v.dd)}</td></tr>)}</tbody></table></div>
        <details><summary>{tr('การคัดเลือกย้อนหลัง 3 ช่วง · 18 ตัวเลือก','Three validation folds · 18 candidates')}</summary>
          <div className="table-scroll"><table>{heads(['Model','Quantile',trades,'1¹','2¹','3¹','Stress¹'])}
          <tbody>{r.choices.map(v=><tr key={v.family+v.q}><th>{v.family}</th><td>{pct(v.q*100,0)}</td><td>{v.trades}</td>
            {v.folds.map((f,i)=><td key={i}>{pct(f.net)}</td>)}<td>{pct(v.stress)}</td></tr>)}</tbody></table></div></details>
        <p className="hint mt-3">{tr('¹ ผลรวมและ Drawdown ใช้งบคงที่ต่อเทรด คิดเมื่อขายแล้ว ขาดทุนสะสมอาจเกิน 100% จึงใช้วิเคราะห์กฎเท่านั้น','¹ Totals and drawdown use fixed budgets and closed trades. Losses can exceed 100% in this diagnostic. These are not funded portfolio returns.')}</p>
      </section>
    </>:<p>{tr('ยังไม่มีรายงานสำหรับระยะนี้','No report available for this horizon.')}</p>}
    <div className="meta-pair"><section className="panel panel-pad"><h2>{tr('เวลาเฉลี่ยในการฝึก · วินาที','Mean benchmark fit · seconds')}</h2>
      <div className="table-scroll"><table>{heads(['Model','CPU','GPU',tr('ใช้จริง','Used')])}<tbody>
        {Object.entries(data?.hardware??{}).map(([k,v])=><tr key={k}><th>{k}</th><td>{format(v.cpu,3)}</td><td>{format(v.gpu,3)}</td><td>{r?.devices[k]?.toUpperCase()??'—'}</td></tr>)}</tbody></table></div>
    </section>
    <section className="panel panel-pad"><h2>{tr('สมุดคำสั่งสดจาก Phase 16','Live depth from Phase 16')}</h2>
      {data?.depth.map(v=><p className="my-3" key={v.symbol}><span className={!error&&Date.now()-v.last<30000?'h-up':'gold'}>{v.symbol}</span> · {format(v.samples,0)} · {timestamp(v.last)}</p>)}
      <p className="hint">{tr('เก็บเฉพาะค่าที่ได้รับขณะออนไลน์ ยังไม่ใช้ความลึกสมุดคำสั่งในผลฝึกย้อนหลัง','Recorded only while online. Historical training excludes order book depth.')}</p></section></div>
  </main>
}
