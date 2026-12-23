import {useEffect,useState} from 'react'
import {ChartNoAxesCombined} from 'lucide-react'
import {useLocale} from './locale'
import './horizons.css'
import './meta.css'

type Stat={n:number;mean:number|null}
type Row=Stat&{rule:string;net:number;stress:number;native:number;dd:number;pf:number|null;sharpe:number|null;
  win:number|null;folds:number[];blocked:string[];mc?:{low:number;high:number;adjusted:number;loss:number}}
type Group={interval:string;detail:string;start:number;end:number;benchmark:{cash:number;partial:number;hold:number};
  timing:{proposals:number;repeated:number;late:Stat;fresh:Stat;immediate:Stat;other:Stat};rows:Row[]}
type Study={groups:Record<string,Group>;trials:number;correction:number}

export default function Strategies21(){
  const {language,setLanguage,t,format}=useLocale()
  const tr=(th:string,en:string)=>language==='th'?th:en
  const [data,set]=useState<Study>()
  const [role,select]=useState('D')
  const [rule,pick]=useState('')
  const [error,fail]=useState(false)
  useEffect(()=>{
    const a=new AbortController()
    fetch('/api/strategies',{signal:a.signal,cache:'no-store'}).then(r=>{
      if(!r.ok)throw Error()
      return r.json()
    }).then(v=>{if(v)set(v);else fail(true)}).catch(()=>{if(!a.signal.aborted)fail(true)})
    return ()=>a.abort()
  },[])
  const names:Record<string,string>={
    base:tr('กฎเดิม','Baseline'),first:tr('สัญญาณใหม่','Fresh signal'),cool:tr('สัญญาณใหม่ + พัก','Fresh + cooldown'),
    pullback:tr('ฟื้นหลังย่อ','Pullback'),retest:tr('ทดสอบแนวเดิม','Retest'),rotate:tr('หมุนตามแรงส่ง','Rotation'),
    cool_run:tr('สัญญาณใหม่ + พัก + ถือต่อ','Fresh + cooldown + runner'),
    pullback_run:tr('ฟื้นหลังย่อ + ถือต่อ','Pullback + runner'),retest_run:tr('ทดสอบแนวเดิม + ถือต่อ','Retest + runner'),
    validation:tr('บวกอย่างน้อย 2 ใน 3 ช่วงหลังเพิ่มต้นทุน','Positive stress return in 2 of 3 periods'),
    sample:tr('อย่างน้อย 100 เทรด','100+ trades'),pf:'PF > 1.3',sharpe:'Sharpe > 1',
    drawdown:tr('เพดาน DD ต่ำกว่า 10%','DD bound below 10%'),expectancy:tr('ผลรวมและค่าเฉลี่ยเป็นบวก','Positive total and mean'),
    cost:tr('กำไรหลังเพิ่มต้นทุน','Positive under stress'),interval:tr('ขอบล่าง 95% เป็นบวก','Positive 95% lower bound'),
    multiple:tr('ขอบล่างหลังปรับจำนวนการทดลองเป็นบวก','Positive adjusted lower bound')}
  const pct=(v?:number|null,n=2)=>v==null?'—':format(v*100,n)+'%'
  const tone=(v:number)=>v>0?'h-up':v<0?'h-down':''
  const stat=(label:string,value:string,color='')=><div key={label}><dt>{label}</dt><dd className={color}>{value}</dd></div>
  const date=(v:number)=>new Date(v).toISOString().slice(0,16).replace('T',' ')
  const heads=(cols:string[])=><thead><tr>{cols.map(v=><th key={v}>{v}</th>)}</tr></thead>
  const g=data?.groups[role], rows=[...g?.rows??[]].sort((a,b)=>b.net-a.net)
  const r=rows.find(x=>x.rule===rule)??rows[0]
  const total=data&&Object.values(data.groups).flatMap(x=>x.rows).filter(x=>!x.blocked.length).length
  const trades=tr('เทรด','Trades'),mean=tr('เฉลี่ย/เทรด','Mean/trade'),stress=tr('เพิ่มต้นทุน','Stress')
  const fmt=(x:Stat)=>format(x.n,0)+' · '+pct(x.mean,3)
  return <main className="workspace hz meta mx-auto">
    <header className="desk-row"><ChartNoAxesCombined className="h-up"/><strong>PAPER DESK</strong><span className="tag">RESEARCH · 21</span>
      <a href="http://127.0.0.1:8787/">{t('Phase 24 · Market scanner')} ↗</a>
      <a href="http://127.0.0.1:8786/">{t('Phase 23 · Adaptive allocation')} ↗</a>
      <a href="http://127.0.0.1:8785/">{t('Phase 22 · Portfolio lab')} ↗</a>
      <a href="http://127.0.0.1:8783/">{t('Phase 20 · Trading costs')} ↗</a>
      <button className="ms-auto" onClick={()=>setLanguage(language==='th'?'en':'th')}>{tr('English','ไทย')}</button></header>
    <div className="workspace-header flex-wrap"><div><h1>{t('Phase 21 · Strategy comparison')}</h1>
      <p>{tr('ผลจำลองช่วงพัฒนา · BTC, ETH, SOL · ไม่มีการส่งคำสั่ง','Development replay · BTC, ETH, SOL · No orders')}</p></div>
      <div className="meta-total"><strong>{total??'—'} / {data?.trials??'—'}</strong>{tr('ผ่านเกณฑ์','qualified')}</div></div>
    {error&&<p role="alert" className="gold">{tr('ยังไม่มีรายงาน กรุณาตรวจบริการและผลการประมวลผล','Report unavailable. Check the local study and service.')}</p>}
    {data&&g&&r&&<>
    <nav className="meta-nav">{Object.entries(data.groups).map(([k,x])=><button key={k} aria-pressed={role===k}
      onClick={()=>{select(k);pick('')}}>{k} · {x.interval}</button>)}</nav>
    <section className="panel panel-pad">
      <div className="desk-row"><h2>{tr('ผลตอบแทนสะสมสุทธิ','Cumulative net returns')}</h2>
        <span className="hint ms-auto">{date(g.start)} – {date(g.end)} UTC · {tr('ไม่รวมเวลาสิ้นสุด','exclusive end')}</span></div>
      <dl className="hz-list">{stat(tr('เงินสด','Cash'),pct(g.benchmark.cash))}
        {stat('Buy & Hold · 45%',pct(g.benchmark.partial),tone(g.benchmark.partial))}
        {stat('Buy & Hold · 100%',pct(g.benchmark.hold),tone(g.benchmark.hold))}
        {stat(names.base,pct(g.rows[0].net),tone(g.rows[0].net))}
        {stat(tr('สูงสุด','Highest')+' · '+names[rows[0].rule],pct(rows[0].net),tone(rows[0].net))}</dl>
      <p className="hint">{tr('เทียบภายในกรอบเวลาเดียวกัน แต่ละกรอบใช้ข้อมูลคนละช่วงและสัดส่วนการถือจริงอาจต่างกัน','Compare within one interval. Dates and actual market exposure vary.')}</p>
    </section>
    <section className="panel"><div className="desk-row"><h2>{tr('เลือกแถวเพื่อดูหลักฐาน','Select a row for evidence')}</h2>
      <span className="hint ms-auto">{g.interval===g.detail?tr('ไม่มีแท่งย่อย','No finer bars'):tr('แท่งย่อย','Detail')+' · '+g.detail}</span></div>
      <div className="table-scroll"><table>{heads([tr('กลยุทธ์','Strategy'),trades,tr('สุทธิ','Net'),stress,tr('แท่งหลัก','Main bars'),mean,tr('ชนะ','Win'),'PF','Sharpe',tr('เพดาน DD','DD bound'),tr('ไม่ผ่าน','Failed')])}
        <tbody>{rows.map(x=><tr key={x.rule} className={r===x?'h-selected':''} onClick={()=>pick(x.rule)}>
          <th><button onClick={()=>pick(x.rule)}>{names[x.rule]}</button></th><td>{format(x.n,0)}</td>
          {[x.net,x.stress,x.native].map((v,i)=><td key={i} className={tone(v)}>{pct(v)}</td>)}
          <td>{pct(x.mean,3)}</td><td>{pct(x.win,1)}</td><td>{format(x.pf)}</td><td>{format(x.sharpe)}</td><td>{pct(x.dd)}</td>
          <td className={x.blocked.length?'gold':'h-up'}>{x.blocked.length} / 9</td></tr>)}</tbody></table></div></section>
    <div className="meta-pair">
      <section className="panel panel-pad"><h2>{names[r.rule]} · {tr('เกณฑ์ที่ยังไม่ผ่าน','Unmet criteria')}</h2>
        <div className="meta-check">{r.blocked.map(k=><p className="gold" key={k}>× {names[k]}</p>)}</div>
        {!r.blocked.length&&<p className="h-up">{tr('ผ่านการคัดกรองเบื้องต้น','Passed development screen')}</p>}
      </section>
      <section className="panel panel-pad"><h2>{tr('ความสม่ำเสมอหลังเพิ่มต้นทุน','Consistency under stress')}</h2>
        <dl className="hz-list">{r.folds.map((v,i)=>stat(tr('ช่วง ','Period ')+(i+1),pct(v),tone(v)))}</dl>
        <dl className="hz-list">{stat(mean+' · 95%',pct(r.mc?.low,3)+' ~ '+pct(r.mc?.high,3))}
          {stat(tr('ขอบล่างหลังปรับ','Adjusted lower bound'),pct(r.mc?.adjusted,3))}</dl>
        <p className="hint">{tr('สุ่มซ้ำครั้งละ 7 วัน 10,000 รอบ · ปรับแบบอนุรักษ์นิยมด้วยตัวหาร','10,000 week-block resamples · Conservative divisor')} {data.correction}</p>
      </section></div>
    <section className="panel panel-pad"><h2>{tr('ตรวจจังหวะเข้าจากช่วงพัฒนาเต็มของ Phase 19','Entry timing across the full Phase 19 development sample')}</h2>
      <p className="hint">{tr('จำนวนเทรดและค่าเฉลี่ยสุทธิ · กลุ่มสัญญาณค้างกับกลุ่มกลับเข้าซื้ออาจซ้อนกัน','Trade count and mean net return · Persistent signals and re-entries may overlap')}</p>
      <dl className="hz-list">{stat(tr('สัญญาณค้าง / ทั้งหมด','Repeated / proposed'),format(g.timing.repeated,0)+' / '+format(g.timing.proposals,0))}
        {stat(tr('สัญญาณใหม่','Fresh'),fmt(g.timing.fresh))}{stat(tr('สัญญาณค้าง','Persistent'),fmt(g.timing.late))}
        {stat(tr('ซื้อแท่งถัดจากที่ขาย','Next bar re-entry'),fmt(g.timing.immediate))}{stat(tr('รายการอื่น','Other entries'),fmt(g.timing.other))}</dl>
      <details><summary>{tr('วิธีอ่านผลและข้อจำกัด','Method and limits')}</summary><p className="desk-row hint">
        {tr('พัก 3 แท่งหลังขาย กลุ่มถือต่อเลื่อนจุดตัดเมื่อบวกหนึ่งเท่าของความเสี่ยง ถือได้นานสองเท่า เมื่อชนสองระดับในแท่งเดียวถือว่าตัดขาดทุนก่อน ค่าธรรมเนียม 0.10% และส่วนต่างรวมราคาคลาดเคลื่อน 0.05% ต่อด้าน เพิ่มอย่างละ 0.05 จุดเปอร์เซ็นต์ในกรณีทดสอบต้นทุน ผลย้อนหลังไม่รับประกันกำไร',
        'Cooldown skips three bars after exit. Runners trail after one risk unit and can hold twice as long. Stops take priority inside ambiguous bars. Each side assumes 0.10% fees and 0.05% friction, each increased by 0.05 percentage points under stress. Past performance cannot guarantee profit.')}</p></details>
    </section></>}
  </main>
}
