import {useEffect,useState} from 'react'
import {Scale} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Stats={n:number;mean:number|null;win:number|null;stress:number|null}
type Sample={n:number;median:number|null;p95:number|null}
type Probe={size:number;symbol:string;n:number;market:number;crossed:number;buy:Sample;sell:Sample;arrival:Sample;roundTrip:Sample;last:number|null}
type Study={audit:{n:number;breakEven:number};before:Stats;chosen:Stats;expected:number|null;signals:number;skipped:number;folds:number;
  scenarios:Record<string,{mean:number;win:number;rates:number[];flips:number}>}
type Snapshot={connected:boolean;study:Record<string,Study>;measurements:null|{at:number;spreads:Record<string,Sample&{last:number|null}>;probes:Probe[]}}

export default function CostLab(){
  const {language,t,setLanguage,format,timestamp}=useLocale()
  const tr=(th:string,en:string)=>language==='th'?th:en
  const [data,set]=useState<Snapshot>()
  const [error,fail]=useState(false)
  const [role,select]=useState('A')
  const [size,choose]=useState(1000)
  useEffect(()=>{
    const a=new AbortController()
    let timer:number
    async function poll(){
      try{
        const r=await fetch('/api/costs',{signal:a.signal,cache:'no-store'})
        if(!r.ok)throw Error()
        set(await r.json());fail(false)
      }catch{if(!a.signal.aborted)fail(true)}
      if(!a.signal.aborted)timer=window.setTimeout(poll,10000)
    }
    void poll()
    return ()=>{a.abort();clearTimeout(timer)}
  },[])
  const d=data?.study[role], m=data?.measurements
  const labels:Record<string,string>={gross:tr('ก่อนต้นทุน','Gross'),fees:tr('ค่าธรรมเนียมเท่านั้น','Fees only'),
    tight:tr('ต้นทุนต่ำ','Tight'),base:tr('สูตรเดิม','Baseline'),stress:tr('ต้นทุนสูง','Stress')}
  const pct=(v?:number|null)=>v==null?'—':format(v*100,4)+'%'
  const tone=(v?:number|null)=>!v?'':v>0?'h-up':'h-down'
  const head=(cols:string[])=><thead><tr>{cols.map(k=><th key={k}>{k}</th>)}</tr></thead>
  const stat=(label:string,value:string)=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>
  const avg=tr('เฉลี่ย/เทรด','Mean/trade'),win=tr('ชนะ','Win rate'),asset=tr('เหรียญ','Asset'),latest=tr('ตัวอย่างล่าสุด','Last sample')
  const unavailable=tr('ไม่พร้อม','Unavailable')
  return <main className="workspace hz meta mx-auto">
    <header className="desk-row"><Scale className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 20</span>
      <a href="http://127.0.0.1:8787/">{t('Phase 24 · Market scanner')} ↗</a>
      <a href="http://127.0.0.1:8786/">{t('Phase 23 · Adaptive allocation')} ↗</a>
      <a href="http://127.0.0.1:8785/">{t('Phase 22 · Portfolio lab')} ↗</a>
      <a href="http://127.0.0.1:8784/">{t('Phase 21 · Strategy comparison')} ↗</a>
      <a href="http://127.0.0.1:8782/">{t('Phase 19 · Trade diagnostics')} ↗</a>
      <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
    <div className="workspace-header flex-wrap"><div><h1>{t('Phase 20 · Trading costs')}</h1>
      <p>{tr('วิเคราะห์เท่านั้น · ไม่มีการส่งคำสั่ง · 1 bps เท่ากับ 0.01%','Research only · No orders · 1 bp equals 0.01%')}</p></div>
      <div className="meta-total"><strong>{pct(d?.audit.breakEven)}</strong>{tr('จุดคุ้มทุนสูตรเดิม','Baseline break-even')}</div></div>
    {error&&<p className="h-down" role="alert">{tr('ขาดการเชื่อมต่อ ข้อมูลอาจเก่า','Disconnected. Results may be stale.')}</p>}
    <nav className="meta-nav">{['1m','5m','15m','1h','4h'].map((v,i)=><button key={v} aria-pressed={role==='ABCDE'[i]}
      onClick={()=>select('ABCDE'[i])}>{'ABCDE'[i]} · {v}</button>)}</nav>
    {d&&<>
    <section className="panel"><div className="desk-row"><h2>{tr('ต้นทุนเปลี่ยนผลแค่ไหน','Cost sensitivity')}</h2>
      <span className="hint ms-auto">{tr('ตรวจยอดแล้ว','Reconciled')} · {format(d.audit.n,0)} {tr('เทรดย้อนหลัง','historical trades')}</span></div>
      <div className="table-scroll"><table>{head([tr('สมมติฐาน','Scenario'),tr('ค่าธรรมเนียม/ด้าน','Fee/side'),'Spread',tr('คลาดเคลื่อน/ด้าน','Slip/side'),avg,win,tr('กำไรหาย','Profit erased')])}
        <tbody>{Object.entries(d.scenarios).map(([k,a])=><tr key={k} className={k==='base'?'h-selected':''}><th>{labels[k]}</th>
          {a.rates.map((v,i)=><td key={i}>{v} bps</td>)}<td className={tone(a.mean)}>{pct(a.mean)}</td><td>{pct(a.win)}</td><td>{format(a.flips,0)}</td></tr>)}</tbody>
      </table></div><p className="desk-row hint">{tr('ใช้จุดเข้าออกเดิมทุกแถว ไม่ได้นำสเปรดวันนี้ไปแทนค่าในอดีต','Identical trade paths across rows. Current spreads are excluded from the replay.')}</p></section>
    <div className="meta-pair">
      <section className="panel panel-pad"><h2>{tr('กรองก่อนเข้าเทรด','Pre-entry cost filter')} · {d.folds} {tr('ช่วง','folds')}</h2>
        <p className="hint">{tr('ข้ามสัญญาณที่คาดว่าจะไม่กำไรหลังเพิ่มต้นทุน','Skip proposals with nonpositive stressed forecasts')}</p>
        <dl className="hz-list">{stat(tr('ข้าม / ข้อเสนอ','Skipped / proposed'),format(d.skipped,0)+' / '+format(d.signals,0))}
          {stat(tr('คาดหลังกรอง','Forecast after filter'),pct(d.expected))}</dl>
        <div className="table-scroll"><table>{head([tr('กลุ่ม','Group'),tr('เทรด','Trades'),avg,labels.stress])}<tbody>
          {[d.before,d.chosen].map((v,i)=><tr key={i}><th>{i?tr('หลังกรอง','After'):tr('ก่อนกรอง','Before')}</th><td>{format(v.n,0)}</td>
            <td className={tone(v.mean)}>{pct(v.mean)}</td><td className={tone(v.stress)}>{pct(v.stress)}</td></tr>)}</tbody></table></div>
        <p className="desk-row gold">{d.chosen.n<100?tr('ตัวอย่างหลังกรองน้อยกว่า 100 เทรด','Fewer than 100 filtered trades'):tr('อยู่ระหว่างวิจัย','Research only')} · {tr('ยังไม่เปิดใช้ในพอร์ต','Inactive in portfolios')}</p>
      </section>
      <section className="panel panel-pad"><h2>{tr('สเปรดที่วัดได้ · 24 ชม.','Observed spread · 24 h')}</h2>
        <p className="hint">Binance Spot · Phase 18 · bps</p>
        <div className="table-scroll"><table>{head([asset,tr('ครั้ง','Samples'),tr('มัธยฐาน','Median'),'P95',latest])}<tbody>
          {['BTCUSDT','ETHUSDT','SOLUSDT'].map(s=>{const x=m?.spreads[s];return <tr key={s}><th>{s}</th><td>{format(x?.n,0)}</td>
            <td>{format(x?.median,4)}</td><td>{format(x?.p95,4)}</td><td>{x?.last?timestamp(x.last):unavailable}</td></tr>})}</tbody></table></div>
        <p className="desk-row hint">{tr('P95 คือค่าที่ 95% ของตัวอย่างไม่เกิน','95% of samples are at or below P95')}</p></section>
    </div></>}
    <section className="panel"><div className="desk-row"><h2>{tr('เปรียบเทียบ Market กับ Limit · 24 ชม.','Market vs limit · 24 h')}</h2>
      <span className={!error&&data?.connected?'h-up':'gold'}>{!error&&data?.connected?tr('กำลังเก็บข้อมูล','Collecting'):unavailable}</span>
      <div className="meta-nav ms-auto">{[100,1000,10000].map(n=><button key={n} aria-pressed={size===n} onClick={()=>choose(n)}>{format(n,0)} USDT</button>)}</div></div>
      <div className="table-scroll"><table>{head([asset,tr('Market วัดได้','Market observed'),tr('ผลกระทบซื้อ','Buy impact'),tr('ผลกระทบขาย','Sell impact'),
        tr('ซื้อเทียบราคาแรก','Buy vs initial ask'),tr('ไปกลับรวมสเปรด','Round trip incl. spread'),tr('Limit ผ่านราคา','Limit crossed'),tr('ไม่ผ่านราคา','Not crossed'),latest])}
        <tbody>{m?.probes.filter(x=>x.size===size).map(x=><tr key={x.symbol}><th>{x.symbol}</th><td>{x.market} / {x.n}</td>
          {[x.buy,x.sell,x.arrival,x.roundTrip].map((a,i)=><td key={i}>{format(a.median!=null&&Math.abs(a.median)<.00005?0:a.median,4)}</td>)}
          <td>{x.n?x.crossed+' / '+x.n:'—'}</td><td>{x.n?x.n-x.crossed:'—'}</td><td>{x.last?timestamp(x.last):unavailable}</td></tr>)}</tbody></table></div>
      <div className="panel-pad hint"><p>{tr('ค่ามัธยฐานหน่วย bps จาก 10 ระดับหลังรอ 250 ms ไม่รวมค่าธรรมเนียม ถ้าปริมาณไม่พอจะไม่ประมาณเพิ่ม','Median bps across 10 levels after 250 ms, excluding fees. Insufficient depth is excluded.')}</p>
        <p>{tr('Limit นับเมื่อมีปริมาณขายเพียงพอต่ำกว่าราคาซื้อเดิมใน 30 วินาที ไม่ยืนยันการจับคู่จริงหรือคิว','Limit counts sufficient asks strictly below the initial bid within 30 seconds. Queue position and fills are unknown.')}</p>
        <p>{tr('อัปเดต','Updated')} {m?timestamp(m.at):'—'}</p></div></section>
  </main>
}
