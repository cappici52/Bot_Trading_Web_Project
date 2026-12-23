import {useEffect,useState} from 'react'
import {Microscope} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Stats={n:number;mean:number|null;win:number|null;stress:number|null}
type Score={base:Stats;chosen:Stats;brier:number;constant:number;accuracy:number;naive:number}
type Study={baseline:Stats;causes:Record<string,number>;costs:Record<string,number>;hours:(Stats&{hour:number;state:string})[];
  btc:Record<string,{base:Stats;positive:Stats}>;model:{threshold:number};validation:Score;train:number}
type Report={research:Record<string,Study>;plan?:{start:number;end:number;release:number};error:boolean;
  final?:Record<string,Partial<Score>&{coverage:number;blocked:string[]}>;
  flow:{symbol:string;n:number;agreement:number|null;last:null|{minute:number;delta:number;cvd:number;book:number}}[]}
type Trade={symbol:string;at:number;exit:number;reason:string;net:number;gross:number;mfe:number;mae:number;cause:string}
export default function Research19(){
  const {language,t,setLanguage,format,timestamp}=useLocale()
  const tr=(th:string,en:string)=>language==='th'?th:en
  const [data,set]=useState<Report>()
  const [role,select]=useState('A')
  const [cause,filter]=useState('')
  const [offset,page]=useState(0)
  const [rows,list]=useState<Trade[]>([])
  const [error,fail]=useState(false)
  const [tradeError,invalid]=useState(false)
  useEffect(()=>{
    const a=new AbortController()
    async function load(){
      try{
        const r=await fetch('/api/research',{signal:a.signal,cache:'no-store'})
        if(!r.ok)throw Error()
        set(await r.json());fail(false)
      }catch{if(!a.signal.aborted)fail(true)}
    }
    void load()
    const id=setInterval(load,30000)
    return ()=>{a.abort();clearInterval(id)}
  },[])
  useEffect(()=>{
    const a=new AbortController()
    list([]);invalid(false)
    fetch('/api/trades/'+role+'?offset='+offset+'&cause='+cause,{signal:a.signal})
      .then(r=>{if(!r.ok)throw Error();return r.json()})
      .then(v=>{if(!a.signal.aborted)list(v)}).catch(()=>{if(!a.signal.aborted)invalid(true)})
    return ()=>a.abort()
  },[role,cause,offset])
  const pct=(v?:number|null)=>v==null?'—':format(100*v,3)+'%'
  const tone=(v?:number|null)=>!v?'':v>0?'h-up':'h-down'
  const labels:Record<string,string>={win:tr('กำไร','Win'),weak:tr('ขึ้นไม่พอชดเชยต้นทุน','Insufficient upside'),
    cost:tr('กำไรหายเพราะต้นทุน','Cost reversal'),giveback:tr('เคยบวกแล้วกลับลง','Gave back gains'),
    positive:tr('บวกทั้งสองช่วงหลังเพิ่มต้นทุน','Positive under stress twice'),negative:tr('ลบทั้งสองช่วง','Negative twice'),
    mixed:tr('ไม่สม่ำเสมอ','Mixed'),thin:tr('ข้อมูลน้อย','Sparse'),gross:tr('ก่อนต้นทุน','Gross'),fee:tr('ค่าธรรมเนียม','Fee'),
    slippage:tr('ราคาคลาดเคลื่อน','Slippage'),spread:tr('สเปรด','Spread'),net:tr('สุทธิ','Net'),stress:tr('เพิ่มต้นทุน','Stress'),
    stop:tr('ตัดขาดทุน','Stop'),trail:tr('เลื่อนจุดตัด','Trail'),time:tr('ครบเวลา','Timeout'),target:tr('ถึงเป้า','Target'),
    reversal:tr('กลับทิศ','Reversal')}
  const heading=(arr:string[])=><thead><tr>{arr.map(v=><th key={v}>{v}</th>)}</tr></thead>
  const stat=(label:string,value:string)=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>
  const d=data?.research[role],v=d?.validation,p=data?.plan,f=data?.final?.[role]
  const count=tr('เทรด','Trades'),mean=tr('สุทธิ/เทรด','Net/trade'),all=tr('ทั้งหมด','All')
  const total=(cause?d?.causes[cause]:d?.baseline.n)??0
  const comparison=(s:Stats)=>format(s.n,0)+' · '+pct(s.mean)
  return <main className="workspace hz meta mx-auto">
    <header className="desk-row"><Microscope className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 19</span>
      <a href="http://127.0.0.1:8787/">{t('Phase 24 · Market scanner')} ↗</a>
      <a href="http://127.0.0.1:8786/">{t('Phase 23 · Adaptive allocation')} ↗</a>
      <a href="http://127.0.0.1:8785/">{t('Phase 22 · Portfolio lab')} ↗</a>
      <a href="http://127.0.0.1:8784/">{t('Phase 21 · Strategy comparison')} ↗</a>
      <a href="http://127.0.0.1:8783/">{t('Phase 20 · Trading costs')} ↗</a>
      <a href="http://127.0.0.1:8781/">{t('Phase 18 · Strategy lab')} ↗</a>
      <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
    <div className="workspace-header flex-wrap"><div><h1>{t('Phase 19 · Trade diagnostics')}</h1>
      <p>{tr('จำลองจากแท่งจริงในชุดพัฒนา · ไม่มีการส่งคำสั่ง','Development replay on real candles · No orders')}</p></div>
      <div className="meta-total"><strong>{format(d?.baseline.n,0)}</strong>{count}</div></div>
    {(error||tradeError||data?.error)&&<p role="alert" className="h-down">{tr('ข้อมูลบางส่วนไม่พร้อม กรุณาตรวจสอบบริการ','Some data unavailable. Check service.')}</p>}
    <nav className="meta-nav">{['1m','5m','15m','1h','4h'].map((v,i)=><button key={v} aria-pressed={role==='ABCDE'[i]}
      onClick={()=>{select('ABCDE'[i]);page(0);filter('')}}>{'ABCDE'[i]} · {v}</button>)}</nav>
    {d&&v&&<>
      <div className="meta-pair">
        <section className="panel panel-pad"><h2>{tr('ต้นทุนเฉลี่ยต่อเทรด','Mean cost per trade')}</h2>
          <dl className="hz-list">{['gross','fee','spread','slippage','net','stress'].map(k=>stat(labels[k],pct(d.costs[k])))}</dl>
          <p className="gold">{labels.cost} · {format(d.costs.flips,0)} {count}</p></section>
        <section className="panel panel-pad"><h2>{tr('ข้อสอบใหม่ 60 วัน','60-day confirmation')}</h2>
          <p className="gold">{f?f.blocked.length?tr('ยังไม่ผ่าน','Not qualified'):tr('ผ่านการตรวจ','Passed'):tr('รอข้อมูลใหม่','Awaiting new observations')}</p>
          {p&&<dl className="hz-list">{stat(tr('เริ่ม','Start'),timestamp(p.start))}{stat(tr('ประกาศหลัง','Release after'),timestamp(p.release))}</dl>}
          {f&&<p>{tr('ครบถ้วน','Coverage')} {pct(f.coverage)} · {mean} {pct(f.chosen?.mean)} · {tr('เกณฑ์ที่ไม่ผ่าน','Failed checks')} {f.blocked.join(', ')||'—'}</p>}
          <p className="hint">{tr('แยกจากการทดลอง 90 วัน · ผลย้อนหลังไม่รับประกันกำไร','Independent of the 90-day study · No guarantee of profit')}</p></section>
      </div>
      <section className="panel panel-pad"><h2>{tr('ตัวกรอง ML · ชุดเลือกเกณฑ์','ML filter · Validation only')}</h2>
        <dl className="hz-list">{stat(tr('ตัวอย่างฝึก','Training samples'),format(d.train,0))}
          {stat(tr('เกณฑ์คัดเลือก','Threshold'),d.model.threshold===1?tr('งดเลือก','Abstain'):pct(d.model.threshold))}
          {stat(tr('ก่อนกรอง · จำนวนและค่าเฉลี่ย','Base · count and mean'),comparison(v.base))}
          {stat(tr('หลังกรอง · จำนวนและค่าเฉลี่ย','Filtered · count and mean'),comparison(v.chosen))}
          {stat(tr('แม่นยำ / ค่าคงที่','Accuracy / constant'),pct(v.accuracy)+' / '+pct(v.naive))}
          {stat('Brier / '+tr('ค่าคงที่','constant'),format(v.brier,4)+' / '+format(v.constant,4))}</dl>
        <p className="hint">{tr('Brier ยิ่งต่ำยิ่งดี · ความแม่นยำใช้จุดแบ่ง 50% · ผลชุดนี้ใช้เลือกเกณฑ์ ยังไม่ใช่ผลสอบใหม่','Lower Brier is better · Accuracy uses 50% · Validation informs selection only')}</p></section>
      <section className="panel"><div className="desk-row"><h2>{tr('ตรวจรายเทรด','Trade review')}</h2>
        <div className="meta-nav">{['','weak','giveback','cost','win'].map(k=><button key={k} aria-pressed={cause===k} onClick={()=>{filter(k);page(0)}}>
          {labels[k]??all} · {format(k?d.causes[k]??0:d.baseline.n,0)}</button>)}</div></div>
        <div className="table-scroll" style={{maxHeight:350}}><table>{heading([tr('เข้า','Entry'),tr('ออก','Exit'),tr('เหรียญ','Asset'),tr('เหตุผลขาย','Exit reason'),labels.gross,labels.net,'MFE','MAE',tr('ผล','Outcome')])}
          <tbody>{rows.map(r=><tr key={r.symbol+r.at}><td>{timestamp(r.at)}</td><td>{timestamp(r.exit)}</td><td>{r.symbol}</td><td>{labels[r.reason]}</td>
            <td>{pct(r.gross)}</td><td className={tone(r.net)}>{pct(r.net)}</td><td>{pct(r.mfe)}</td><td>{pct(r.mae)}</td><td>{labels[r.cause]}</td></tr>)}</tbody></table></div>
        <div className="desk-row meta-nav"><button disabled={!offset} onClick={()=>page(offset-20)}>← {tr('ก่อนหน้า','Previous')}</button>
          {total?offset+1:0}–{offset+rows.length} / {total}<button disabled={offset+20>=total} onClick={()=>page(offset+20)}>{tr('ถัดไป','Next')} →</button></div></section>
      <div className="meta-pair"><section className="panel panel-pad"><h2>{tr('ชั่วโมงเข้าเทรดตามเวลาไทย','Bangkok entry hours')}</h2>
        <div className="table-scroll" style={{maxHeight:310}}><table>{heading([tr('ชั่วโมง','Hour'),count,mean,tr('ความสม่ำเสมอ','Consistency')])}
          <tbody>{d.hours.map(h=><tr key={h.hour}><td>{h.hour}</td><td>{h.n}</td><td className={tone(h.mean)}>{pct(h.mean)}</td><td>{labels[h.state]}</td></tr>)}</tbody></table></div></section>
        <section className="panel panel-pad"><h2>{tr('กรองเมื่อ BTC บวกใน 6 แท่ง','Positive BTC return over 6 bars')}</h2>
          {Object.entries(d.btc).map(([s,a])=><dl className="hz-list" key={s}>{stat(s+' · '+all,comparison(a.base))}{stat(tr('เมื่อ BTC ขึ้น','When BTC rises'),comparison(a.positive))}</dl>)}
          <p className="hint">{count} · {mean}</p></section></div>
      <section className="panel panel-pad"><h2>{tr('สมุดคำสั่งและแรงซื้อขาย · 24 ชั่วโมง','Book and taker flow · 24 hours')}</h2>
        <p className="hint">{tr('แสดงสัดส่วนที่ไปทางเดียวกันเมื่อจับคู่ได้ 100 นาทีขึ้นไป ค่านี้ไม่ได้วัดความแม่นในการทำนาย','Agreement requires 100 matched minutes. It does not measure predictive accuracy.')}</p>
        {!data.flow.length&&<p>{tr('ยังไม่มีข้อมูล','Unavailable')}</p>}
        {data.flow.map(a=><dl className="hz-list" key={a.symbol}>{stat(a.symbol,a.last?timestamp(a.last.minute):'—')}{stat(tr('นาที','Minutes'),String(a.n))}
          {stat(tr('ทิศเดียวกัน','Agreement'),pct(a.agreement))}{stat('Delta',format(a.last?.delta,0))}{stat('CVD',format(a.last?.cvd,0))}
          {stat(tr('ไม่สมดุล','Imbalance'),a.last?format(a.last.book)+'%':'—')}</dl>)}</section>
    </>}
  </main>
}
