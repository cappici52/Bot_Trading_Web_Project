import {useEffect,useState} from 'react'
import {FlaskConical} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Group=Record<string,{mean:number;n:number}>
type Stats={n:number;mean:number|null;net:number;stress:number;win:number|null;pf:number|null;sharpe:number|null;dd:number;
  mc?:{low:number;high:number;loss:number;p5:number;adjusted:number};asset?:Group;state?:Group;hour?:Group;exit?:Group}
type Trial={role:string;rule:string;policy:string;period:number;cut:number;folds:Stats[];test:Stats;noon:Stats;blocked:string[]}
type Flow={symbol:string;last:number|null;depth:null|{bid_depth:number;ask_depth:number;imbalance:number;spread_bps:number;valid_until:number};
  pressure:null|{minute:number;buy:number;sell:number;delta:number;cvd:number;streak:number;volume_z:number|null}}
type Snapshot={at:number;results:null|{trials:number;rows:Trial[];end:number};audit?:Record<string,Record<string,number>>;
  flow:Flow[];halted:boolean;pilots:{name:string;equity:number|null;positions:number;orders:number}[]}
const intervals=['1m','5m','15m','1h','4h']
const date=(v:number)=>new Date(v).toISOString().slice(0,10)

export default function EdgeStudy(){
  const {language,setLanguage,t,format,timestamp}=useLocale()
  const tr=(th:string,en:string)=>language==='th'?th:en
  const [data,set]=useState<Snapshot>()
  const [role,select]=useState('A')
  const [rule,pick]=useState('')
  const [error,fail]=useState(false)
  const [clock,tick]=useState(Date.now())
  const [controlError,warn]=useState(false)
  useEffect(()=>{
    const abort=new AbortController()
    let timer:number
    async function poll(){
      try{
        const r=await fetch('/api/edge',{signal:abort.signal,cache:'no-store'})
        if(!r.ok) throw Error()
        set(await r.json())
        fail(false)
      }catch{fail(true)}
      if(!abort.signal.aborted)timer=window.setTimeout(poll,2400)
    }
    void poll()
    const id=setInterval(()=>tick(Date.now()),500)
    return ()=>{abort.abort();clearTimeout(timer);clearInterval(id)}
  },[])
  async function control(){
    try{
      const r=await fetch('/api/edge/'+(data?.halted?'resume':'halt'),{method:'POST',headers:{'x-paper-desk':'phase18'}})
      if(!r.ok)throw Error()
      const state=await r.json()
      set(prev=>prev&&({...prev,halted:state.halted}))
      warn(false)
    }catch{warn(true)}
  }
  const labels:Record<string,string>={
    validation:tr('รอบคัดเลือก','Development folds'),sample:tr('อย่างน้อย 100 เทรด','100+ trades'),pf:'PF > 1.3',sharpe:'Sharpe > 1',
    drawdown:'DD < 10%',expectancy:tr('กำไรเฉลี่ยและสุทธิเป็นบวก','Positive average and total'),
    cost:tr('ยังบวกเมื่อต้นทุนสูงขึ้น','Positive under stress'),interval:tr('ขอบล่าง 95% เป็นบวก','Positive 95% lower bound'),
    multiple:tr('ผ่านหลังปรับจำนวนการทดลอง','Multiple testing correction'),
    fixed:tr('คงที่','Fixed'),atr:'ATR',staged:tr('แบ่งขาย','Staged'),
    asset:tr('เหรียญ','Asset'),state:tr('ภาวะตลาด','Regime'),hour:tr('ชั่วโมงไทย','Bangkok hour'),exit:tr('เหตุผลขาย','Exit'),
    early:tr('เริ่มขึ้น','Early'),up:tr('ขาขึ้น','Up'),range:tr('แกว่งในกรอบ','Range'),volatile:tr('ผันผวน','Volatile'),
    stop:tr('ตัดขาดทุน','Stop'),protected:tr('ล็อกกำไร','Protected'),time:tr('ครบเวลา','Timeout'),target:tr('ถึงเป้า','Target'),
    trend:tr('ตามแนวโน้ม','Trend'),pullback:tr('ซื้อเมื่อย่อ','Pullback'),breakout:tr('ทะลุกรอบ','Breakout'),retest:tr('ทดสอบแนวเดิม','Retest'),
    reversion:tr('กลับสู่ค่าเฉลี่ย','Reversion'),momentum:tr('แรงส่ง','Momentum'),squeeze:tr('กรอบบีบตัว','Squeeze'),vwap:'VWAP',
    sweep:tr('หลุดแล้วกลับ','Sweep'),volume:tr('ปริมาณพุ่ง','Volume'),donchian:'Donchian',relative:tr('แข็งกว่าตลาด','Relative strength')}
  const pct=(v?:number|null)=>v==null?'—':format(v*100,2)+'%'
  const tone=(v:number)=>v>0?'h-up':v<0?'h-down':''
  const all=data?.results?.rows??[]
  const rows=all.filter(r=>r.role===role).sort((a,b)=>b.test.net-a.test.net)
  const c=rows.find(r=>r.rule===rule)??rows[0], m=c?.test, mc=m?.mc, audit=data?.audit?.[role]
  const stale=error||!data||clock-data.at>6000
  const heads=(cols:string[])=><thead><tr>{cols.map(h=><th key={h}>{h}</th>)}</tr></thead>
  const stat=(label:string,value:string)=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>
  const trades=tr('เทรด','Trades'),net=tr('สุทธิ','Net'),stress=tr('เพิ่มต้นทุน','Stress'),mean=tr('สุทธิ/เทรด','Net/trade')
  return <main className="workspace hz meta mx-auto">
    <header className="desk-row"><FlaskConical className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 18</span>
      <a href="http://127.0.0.1:8787/">{t('Phase 24 · Market scanner')} ↗</a>
      <a href="http://127.0.0.1:8786/">{t('Phase 23 · Adaptive allocation')} ↗</a>
      <a href="http://127.0.0.1:8785/">{t('Phase 22 · Portfolio lab')} ↗</a>
      <a href="http://127.0.0.1:8784/">{t('Phase 21 · Strategy comparison')} ↗</a>
      <a href="http://127.0.0.1:8783/">{t('Phase 20 · Trading costs')} ↗</a>
      <a href="http://127.0.0.1:8782/">{t('Phase 19 · Trade diagnostics')} ↗</a>
      <a href="http://127.0.0.1:8780/">{t('Phase 17 · Model research')} ↗</a>
      <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
    <div className="workspace-header flex-wrap"><div><h1>{t('Phase 18 · Strategy lab')}</h1>
      <p>{tr('ผลย้อนหลังจาก Binance Spot · เงินจำลองเท่านั้น','Binance Spot history · Simulation only')} · {data?.results?.trials??'—'} {tr('ชุดทดลอง','trials')}</p></div>
      <div className="meta-total"><strong>{data?.pilots.length??'—'} / {all.length}</strong>{tr('ผ่านเกณฑ์','qualified')}</div></div>
    {(error||controlError||data&&stale)&&<p role="alert" className="h-down">{tr('ตรวจสอบการเชื่อมต่อ ข้อมูลอาจเก่า','Check connection. Data may be stale.')}</p>}
    <nav className="meta-nav">{intervals.map((v,i)=><button key={v} aria-pressed={role==='ABCDE'[i]} onClick={()=>{select('ABCDE'[i]);pick('')}}>{'ABCDE'[i]} · {v}</button>)}</nav>
    <section className="panel"><div className="desk-row"><h2>{tr('ผลสอบหลังล็อกกลยุทธ์','Frozen test results')}</h2>
      {c&&<span className="hint ms-auto">{date(c.cut)} – {date(data!.results!.end)} UTC · {tr('ไม่รวมวันสิ้นสุด','exclusive end')}</span>}</div>
      {!c?<p className="panel-pad">{tr('รอผลการทดลอง','Awaiting results')}</p>:<div className="table-scroll"><table>
      {heads([tr('กลยุทธ์','Strategy'),tr('ทางออก','Exit'),trades,net,stress,tr('เที่ยงถึงเที่ยงคืน','Noon to midnight'),mean,tr('ชนะ','Win'),'PF','Sharpe',tr('เพดาน DD','DD bound'),tr('ไม่ผ่าน','Failed checks')])}
      <tbody>{rows.map(r=><tr key={r.rule} className={r===c?'h-selected':''} onClick={()=>pick(r.rule)}>
        <th><button onClick={()=>pick(r.rule)}>{labels[r.rule]} · {r.period}</button></th><td>{labels[r.policy]}</td><td>{r.test.n}</td>
        {[r.test.net,r.test.stress,r.noon.net].map((v,i)=><td key={i} className={tone(v)}>{pct(v)}</td>)}
        <td>{pct(r.test.mean)}</td><td>{pct(r.test.win)}</td><td>{format(r.test.pf)}</td><td>{format(r.test.sharpe)}</td><td>{pct(r.test.dd)}</td>
        <td className={r.blocked.length?'gold':'h-up'}>{r.blocked.length} / 9</td></tr>)}</tbody></table></div>}</section>
    {c&&<><div className="meta-pair">
      <section className="panel panel-pad"><h2>{labels[c.rule]} · {tr('เกณฑ์ที่ยังไม่ผ่าน','Unmet criteria')}</h2>
        <div className="meta-check">{c.blocked.map(k=><p className="gold" key={k}>× {labels[k]}</p>)}</div>
        {!c.blocked.length&&<p className="h-up">{tr('ผ่านครบ','Qualified')}</p>}
        <dl className="hz-list">{c.folds.map((v,i)=>stat(stress+' · '+(i+1),pct(v.stress)+' / '+v.n))}</dl>
      </section>
      <section className="panel panel-pad"><h2>{tr('สุ่มซ้ำเป็นช่วง 7 วัน','7-day block bootstrap')} · 10,000</h2>
        <dl className="hz-list">{stat(mean+' · 95%',pct(mc?.low)+' ~ '+pct(mc?.high))}{stat(tr('ขอบล่างหลังปรับ','Adjusted lower bound'),pct(mc?.adjusted))}
        {stat(tr('สัดส่วนที่ไม่กำไร','Nonpositive paths'),pct(mc?.loss))}{stat(net+' · P5',pct(mc?.p5))}</dl>
        <p className="hint">{tr('ผลย้อนหลังไม่รับประกันกำไร เลือกแถวเพื่อดูรายละเอียด','Past results do not guarantee profits. Select a row for details.')}</p>
      </section></div>
      <div className="hz-grid">{(['asset','state','hour','exit'] as const).map(key=><section key={key} className="panel panel-pad">
        <h2>{labels[key]}</h2><div className="meta-groups"><div><span></span><b>{trades}</b><b>{mean}</b></div>
        {Object.entries(m[key]??{}).map(([k,v])=><div key={k}><span>{labels[k]??k}</span><b>{v.n}</b><b className={tone(v.mean)}>{pct(v.mean)}</b></div>)}</div></section>)}</div></>}
    {audit&&<section className="panel panel-pad"><h2>{tr('ตรวจกลยุทธ์เดิมในช่วงพัฒนา','Baseline audit during development')}</h2>
      <dl className="hz-list">{stat(trades,format(audit.count,0))}{stat(tr('ก่อนต้นทุน','Gross'),format(audit.gross,3)+'%')}
      {stat(tr('ต้นทุน','Drag'),format(audit.drag,3)+'%')}{stat(mean,format(audit.net,3)+'%')}{stat('MFE',format(audit.mfe)+'%')}{stat('MAE',format(audit.mae)+'%')}</dl></section>}

    <section className="panel"><div className="desk-row"><h2>{tr('แรงซื้อขายสด · 10 ระดับ','Live flow · Top 10')} · USDT</h2>
      <span className="hint">{tr('ยอดสะสมเริ่มใหม่เมื่อขาดช่วง · Z ใช้ 30 นาทีก่อนหน้า','CVD resets on gaps · Z uses 30 prior minutes')}</span></div>
      <div className="table-scroll"><table>{heads([labels.asset,'Bid','Ask',tr('ไม่สมดุล','Imbalance'),'Spread · bps',tr('ซื้อ','Buy'),tr('ขาย','Sell'),'Delta','CVD',tr('นาทีต่อเนื่อง','Minutes'),'Volume Z',tr('นาทีล่าสุด','Last minute')])}
        <tbody>{data?.flow.map(f=>{
          const d=!stale&&f.depth&&f.depth.valid_until>=clock?f.depth:null
          const p=d&&f.pressure&&clock<f.pressure.minute+120000?f.pressure:null
          return <tr key={f.symbol}><th>{f.symbol} {!d&&tr('ไม่พร้อม','Unavailable')}</th><td>{format(d?.bid_depth,0)}</td><td>{format(d?.ask_depth,0)}</td>
          <td>{d?format(d.imbalance)+'%':'—'}</td><td>{format(d?.spread_bps,3)}</td><td>{format(p?.buy,0)}</td><td>{format(p?.sell,0)}</td>
          <td className={tone(p?.delta??0)}>{format(p?.delta,0)}</td><td>{format(p?.cvd,0)}</td><td>{p?.streak??'—'}</td>
          <td>{format(p?.volume_z)}</td><td>{f.last?timestamp(f.last):'—'}</td></tr>
        })}</tbody></table></div></section>
    <section className="panel panel-pad"><div className="desk-row"><h2>{tr('พอร์ตทดลองล่วงหน้า','Forward pilots')} · Phase 18</h2>
      <button className="ms-auto tag h-down" disabled={!data} onClick={control}>{data?.halted?tr('เริ่มใหม่','Resume'):tr('หยุดฉุกเฉิน','Emergency stop')}</button></div>
      {data&&!data.pilots.length&&<p>{tr('ยังไม่เปิดพอร์ต รอกลยุทธ์ผ่านครบทุกข้อ','No portfolios opened. All gates must pass.')}</p>}
      {data?.pilots.map(a=><p key={a.name}>{a.name} · {stale?'—':format(a.equity)} USDT · {tr('ถืออยู่','Positions')} {a.positions} · {tr('รอจับคู่','Pending')} {a.orders}</p>)}
    </section>
  </main>
}
