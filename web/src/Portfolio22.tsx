import {useState,useEffect} from 'react'
import {ChartSpline} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Row={n:number;gross:number;net:number;stress:number;drag:number;dd:number;sharpe:number|null;
  regimes:Record<string,{n:number;net:number}>;thirds:number[];interval:number[]|null}
type Trade={symbol:string;at:number;exit:number;reason:string;hours:number;net:number;gross:number;mfe:number;giveback:number}
type Study={start:number;end:number;missing:number;rows:Record<string,Row>;chart:Record<string,number>[];
  missed:Record<string,{invested:number;upsideFlat:number;downsideFlat:number}>;
  audit:{total:{n:number;win:number;mean:number;hours:number;giveback:number};trades:Trade[]}}

export default function Portfolio22(){
  const {language,t,setLanguage,format,timestamp}=useLocale()
  const tr=(th:string,en:string)=>language==='th'?th:en
  const [data,set]=useState<Study>()
  const [key,pick]=useState('mix')
  const [bench,compare]=useState('hold80')
  const [error,fail]=useState(false)
  useEffect(()=>{
    const a=new AbortController()
    fetch('/api/portfolios',{signal:a.signal,cache:'no-store'}).then(r=>{
      if(!r.ok)throw Error()
      return r.json()
    }).then(v=>{if(v)set(v);else fail(true)}).catch(()=>{if(!a.signal.aborted)fail(true)})
    return ()=>a.abort()
  },[])
  const labels:Record<string,string>={
    cash:tr('เงินสด','Cash'),hold:'Buy & Hold 100%',hold80:'Buy & Hold 80%',hold45:'Buy & Hold 45%',
    original:tr('ทดสอบแนวเดิม · Phase 21','Retest · Phase 21'),confirmed:tr('ยืนยันด้วย Volume + ATR','Volume + ATR confirmation'),
    adaptive:tr('เลื่อนจุดตัดตาม ATR','ATR trailing stop'),combined:tr('ยืนยัน + เลื่อนตาม ATR','Confirmed + ATR trail'),
    trend:tr('ถือเมื่อขึ้น','Trend holding'),mix:tr('พอร์ตผสม · กฎเดิม','Mix · original'),mixNew:tr('พอร์ตผสม · กฎใหม่','Mix · revised'),
    up:tr('ขาขึ้น','Up'),down:tr('ขาลง','Down'),range:tr('ออกข้าง','Range'),unknown:tr('ข้อมูลไม่พอ','Unknown'),
    stop:tr('ตัดขาดทุน','Stop'),trail:tr('จุดตัดเลื่อน','Trail'),time:tr('ครบเวลา','Timeout')}
  const pct=(v?:number|null)=>v==null?'—':format(100*v,2)+'%'
  const tone=(v:number)=>v>0?'h-up':v<0?'h-down':''
  const heads=(a:string[])=><thead><tr>{a.map(k=><th key={k}>{k}</th>)}</tr></thead>
  const stat=(k:string,v:string,cls='')=><div key={k}><dt>{k}</dt><dd className={cls}>{v}</dd></div>
  const date=(v:number)=>new Date(v).toISOString().slice(0,16).replace('T',' ')
  const row=data?.rows[key],a=data?.audit.total
  const points=data?.chart??[]
  const all=points.flatMap(p=>[p[key],p[bench]])
  const top=Math.max(1.05,...all),bottom=Math.min(.95,...all)
  const y=(v:number)=>14+156*(top-v)/(top-bottom)
  const line=(k:string)=>['0,'+y(1),...points.map((v,i)=>((i+1)*800/points.length)+','+y(v[k]))].join(' ')
  const asset=tr('เหรียญ','Asset'),net=tr('สุทธิ','Net'),gross=tr('ก่อนต้นทุน','Gross'),trades=tr('เทรด','Trades')
  return <main className="workspace hz meta mx-auto">
    <header className="desk-row"><ChartSpline className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 22</span>
      <a href="http://127.0.0.1:8787/">{t('Phase 24 · Market scanner')} ↗</a>
      <a href="http://127.0.0.1:8786/">{t('Phase 23 · Adaptive allocation')} ↗</a>
      <a href="http://127.0.0.1:8784/">{t('Phase 21 · Strategy comparison')} ↗</a>
      <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
    <div className="workspace-header flex-wrap"><div><h1>{t('Phase 22 · Portfolio lab')}</h1>
      <p>{tr('จำลองช่วงพัฒนา · BTC, ETH, SOL · ไม่มีการส่งคำสั่ง','Development replay · BTC, ETH, SOL · No orders')}</p></div>
      {data&&<span className="hint">{date(data.start)} – {date(data.end)} UTC</span>}</div>
    {error&&<p role="alert" className="gold">{tr('รายงานยังไม่พร้อม ตรวจบริการและผลการประมวลผล','Report unavailable. Check the service and study.')}</p>}
    {data&&row&&a&&<>
      <section className="panel panel-pad">
        <div className="desk-row"><h2>{labels[key]}</h2><div className="meta-nav ms-auto">{['hold45','hold80','hold','cash'].map(k=>
          <button key={k} aria-pressed={bench===k} onClick={()=>compare(k)}>{labels[k]}</button>)}</div></div>
        <dl className="hz-list">{stat(tr('ผลสะสมสุทธิ','Cumulative net'),pct(row.net),tone(row.net))}
          {stat(labels[bench],pct(data.rows[bench].net),'gold')}{stat(tr('ส่วนต่าง (จุดเปอร์เซ็นต์)','Difference (pp)'),format(100*(row.net-data.rows[bench].net)))}
          {stat('Max DD',pct(row.dd))}{stat(tr('เมื่อต้นทุนสูงขึ้น','Higher costs'),pct(row.stress),tone(row.stress))}</dl>
        <div style={{display:'grid',gridTemplateColumns:'65px minmax(0,1fr)'}}>
          <div className="hint" style={{display:'flex',flexDirection:'column',justifyContent:'space-between',paddingBlock:5}}><span>{pct(top-1)}</span><span>{pct(bottom-1)}</span></div>
          <svg role="img" aria-label={tr('ผลสะสมรายสัปดาห์','Weekly cumulative returns')} width="100%" height="184" viewBox="0 0 800 184" preserveAspectRatio="none">
            {[top,1,bottom].map(v=><line key={v} x1="0" x2="800" y1={y(v)} y2={y(v)} stroke="var(--line)" strokeDasharray={v===1?'4 3':undefined}/>)}
            {[bench,key].map((k,i)=><polyline key={i} points={line(k)} fill="none" stroke={i?'var(--mint)':'#e5b550'} strokeWidth="2" vectorEffect="non-scaling-stroke"/>)}
          </svg></div>
        <p className="hint">{tr('รายสัปดาห์ · เส้นประคือ 0% · พอร์ตผสมเริ่มที่ตามแนวโน้ม 50% เทรดสั้น 30% เงินสด 20%','Weekly · Dashed line at 0% · Mix starts with 50% trend, 30% tactical, 20% cash')}</p>
      </section>
      <section className="panel"><div className="desk-row"><h2>{tr('เลือกพอร์ตเพื่อดูรายละเอียด','Select a portfolio for details')}</h2>
        <span className="hint ms-auto">{tr('แท่ง 15 นาทีที่ขาดต่อเหรียญ','Missing 15m bars per asset')} · {data.missing}</span></div>
        <div className="table-scroll"><table>{heads([tr('พอร์ต','Portfolio'),trades,gross,net,tr('ต้นทุนสะสม (จุดเปอร์เซ็นต์)','Cost drag (pp)'),tr('เพิ่มต้นทุน','Stress'),'Max DD','Sharpe'])}
          <tbody>{Object.entries(data.rows).map(([k,x])=><tr key={k} className={key===k?'h-selected':''} onClick={()=>pick(k)}>
            <th><button onClick={()=>pick(k)}>{labels[k]}</button></th><td>{x.n}</td><td>{pct(x.gross)}</td><td className={tone(x.net)}>{pct(x.net)}</td>
            <td>{format(100*x.drag)}</td><td className={tone(x.stress)}>{pct(x.stress)}</td><td>{pct(x.dd)}</td><td>{format(x.sharpe)}</td></tr>)}</tbody></table></div>
        <p className="desk-row hint">{tr('กฎเดิมและกฎย่อยใช้ทุนสูงสุด 45% ตอนเริ่ม ส่วนถือเมื่อขึ้นใช้เต็มพอร์ต สัดส่วนเปลี่ยนตามผลตอบแทน','Standalone retests start with up to 45% exposure. Trend holding can use 100%. Weights drift with returns.')}</p></section>
      <div className="meta-pair"><section className="panel panel-pad"><h2>{tr('ผลตามภาวะตลาด','Regime attribution')} · {labels[key]}</h2>
        <dl className="hz-list">{Object.entries(row.regimes).map(([k,x])=>stat(labels[k],x.n?pct(x.net):'—',tone(x.net)))}</dl>
        <p className="hint">{tr('ใช้ทิศทางของอย่างน้อย 2 เหรียญจากแท่งชั่วโมงที่ปิดแล้ว คูณผลตอบแทนช่วงละ 15 นาทีในแต่ละภาวะ','Two-asset majority from closed hours. Compounded 15-minute contributions per regime.')}</p></section>
        <section className="panel panel-pad"><h2>{tr('แบ่งเวลา 3 ช่วง','Three time slices')}</h2>
          <dl className="hz-list">{row.thirds.map((v,i)=>stat(tr('ช่วง ','Period ')+(i+1),pct(v),tone(v)))}</dl>
          <p>{tr('ช่วงความเชื่อมั่น 95% ของผลต่างรายสัปดาห์เทียบซื้อถือ 80%','95% interval for weekly relative performance vs 80% hold')}</p>
          <strong>{pct(row.interval?.[0])} – {pct(row.interval?.[1])}</strong></section></div>
      <section className="panel panel-pad"><h2>{tr('ช่วงที่กฎเดิมพลาดขาขึ้นและหลบขาลง','Missed upside and avoided downside · Original rule')}</h2>
        <div className="table-scroll"><table>{heads([asset,tr('เวลาที่ถือ','Time held'),tr('ขาขึ้นที่พลาด','Upside missed'),tr('ขาลงที่หลบได้','Downside avoided')])}
        <tbody>{Object.entries(data.missed).map(([s,v])=><tr key={s}><th>{s}</th><td>{pct(v.invested)}</td><td>{pct(v.upsideFlat)}</td><td>{pct(v.downsideFlat)}</td></tr>)}</tbody></table></div>
        <p className="hint">{tr('วัดจากผลรวมการเปลี่ยนแปลงราคาแบบลอการิทึมบวกและลบ แยกเฉพาะช่วงที่ว่างทั้งแท่ง ไม่คิดข้ามช่องว่าง','Shares of positive and negative log moves spent fully flat. Gaps excluded.')}</p></section>
      <section className="panel panel-pad"><h2>{tr('ตรวจรายเทรดของกฎเดิม','Original trade audit')}</h2>
        <dl className="hz-list">{stat(trades,String(a.n))}{stat(tr('ชนะ','Win rate'),pct(a.win))}{stat(tr('เฉลี่ยสุทธิ','Mean net'),pct(a.mean))}
          {stat(tr('ชั่วโมงเฉลี่ย','Mean hours'),format(a.hours))}{stat(tr('ถอยจากจุดสูงสุดเฉลี่ย','Mean giveback'),pct(a.giveback))}</dl>
        <details><summary>{tr('เปิดดูรายการและเหตุผลขาย','Show trades and exit reasons')}</summary>
        <div className="table-scroll" style={{maxHeight:360}}><table>{heads([asset,tr('เข้า','Entry'),tr('ออก','Exit'),tr('เหตุผล','Reason'),gross,net,'MFE',tr('ถอยจากจุดสูงสุด','Giveback')])}
          <tbody>{data.audit.trades.map(x=><tr key={x.symbol+x.at}><th>{x.symbol}</th><td>{timestamp(x.at)}</td><td>{timestamp(x.exit)}</td>
            <td>{labels[x.reason]}</td><td>{pct(x.gross)}</td><td className={tone(x.net)}>{pct(x.net)}</td><td>{pct(x.mfe)}</td><td>{pct(x.giveback)}</td></tr>)}</tbody></table></div></details>
        <p className="desk-row hint">{tr('เกณฑ์ยืนยันใช้ปริมาณไม่น้อยกว่าค่าเฉลี่ย 24 แท่งและราคาปิดเหนือแนวเดิมไม่เกินครึ่ง ATR ผลช่วงพัฒนาไม่รับประกันกำไร','Confirmation requires prior 24-bar average volume or more and a close within half an ATR above the level. Development results cannot guarantee profits.')}</p>
      </section>
    </>}
  </main>
}
