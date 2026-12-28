import {useEffect,useState} from 'react'
import type {Report} from './Planner35'
import {collect,type Group} from './outcomes68'
import {useLocale} from './locale'

type Props={data?:Report;symbol:string;labels:Record<string,string>;match?:{scale:string;state:string}}

export default function Evidence68({data,symbol,labels,match}:Props){
 const {language,format:f}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const [groups,set]=useState<Group[]|null>()
 const [scale,frame]=useState(''),[market,regime]=useState('')
 const [retry,reload]=useState(0)
 const signature=data&&JSON.stringify([data.stats,data.queue.map(x=>[x.id,x.state]),data.journal[0]?.id])
 useEffect(()=>{
  set(undefined)
  if(!data)return
  const c=new AbortController()
  const read=async(offset:number)=>{
   const res=await fetch('/api/planner?offset='+offset+'&compact=true',
    {signal:AbortSignal.any([c.signal,AbortSignal.timeout(10000)]),cache:'no-store'})
   if(!res.ok)throw Error()
   return res.json()
  }
  let timer=0
  collect(data,read).then(rows=>{if(!c.signal.aborted)set(rows)}).catch(()=>{
   if(!c.signal.aborted){set(null);timer=window.setTimeout(()=>reload(n=>n+1),15000)}
  })
  return ()=>{c.abort();clearTimeout(timer)}
 },[signature,retry])
 const scan=data?.scans[symbol]?.plan
 const interval=match?.scale??scale,condition=match?.state??market
 const rows=groups?.filter(g=>g.symbol===symbol&&(!interval||interval===g.scale)&&(!condition||condition===g.market))
 const sum=(field:'closed'|'wins'|'losses'|'flat'|'total'|'pnl'|'gaps'|'pending'|'skipped'|'unknown')=>
  rows?.reduce((n,r)=>n+r[field],0)??0
 const closed=sum('closed')
 const rate=(w:number,n:number)=>n?f(w*100/n,1)+'%':'—'
 if(match)return <section className="panel panel-pad mt-4">
  <h2>{tr('ผลแผนจำลองที่คล้ายกัน','Similar forward observations')} · {symbol} / {interval} / {labels[condition]}</h2>
  {!groups?<p>{groups===null?tr('โหลดประวัติไม่สำเร็จ กำลังลองใหม่','History unavailable. Retrying…'):'…'}</p>:<>
   <p>{tr('ปิดครบ','Completed')} {closed} · {tr('กำไร','Wins')} {sum('wins')} · {tr('ขาดทุน','Losses')} {sum('losses')} · {tr('เท่าทุน','Flat')} {sum('flat')} · {tr('สุทธิ','Net')} {closed?f(sum('pnl'))+' USDT':'—'}</p>
   <p>{closed<30?tr('ยังมีผลปิดไม่ถึง 30 แผน จึงยังไม่แสดงอัตราชนะ','Win rate hidden until 30 completed plans'):tr('อัตราชนะในอดีต ','Observed win rate ')+rate(sum('wins'),closed)}</p>
   <p className="hint">{tr('ขาดช่วง','Gaps')} {sum('gaps')} · {tr('ค้างอยู่','Pending')} {sum('pending')} · {tr('ข้ามหรือไม่สมบูรณ์','Skipped or incomplete')} {sum('unknown')+sum('skipped')} · {tr('นับเฉพาะผลปิดสด ไม่รวมผลกู้ย้อนหลัง ยังไม่มีค่าความมั่นใจสำหรับแผนนี้','Forward closes only. Recovered results excluded. No predictive confidence for this plan.')}</p>
  </>}
 </section>
 return <section className="panel panel-pad mt-4">
 <h2>{tr('ผลแผนที่บันทึกอัตโนมัติ','Tracked plan outcomes')} · {symbol.slice(0,3)} / USDT</h2>
 <p className="hint">{tr('เลือกเหรียญด้านบน · จัดกลุ่มตามกรอบเวลาและสภาพตลาดตอนบันทึกแผน','Select an asset above. Groups use timeframe and market at observation time.')}</p>
 <div className="meta-nav my-3 flex-wrap">
 {['','15m','1h','4h'].map(v=><button key={v} aria-pressed={scale===v} onClick={()=>frame(v)}>{v||tr('ทุกกรอบเวลา','All intervals')}</button>)}
 </div><div className="meta-nav mb-3 flex-wrap">
 {['','up','down','range','volatile'].map(v=><button key={v} aria-pressed={market===v} onClick={()=>regime(v)}>{labels[v]??tr('ทุกสภาพตลาด','All regimes')}</button>)}
 {scan&&<button onClick={()=>{frame(scan.scale);regime(scan.state)}}>{tr('ตรงกับสแกนล่าสุด','Match latest scan')}</button>}</div>
 {!data||groups===null?<p>{tr('ข้อมูลไม่ครบ กำลังลองใหม่','Incomplete journal. Retrying.')}</p>:!rows?<p>…</p>:!rows.length?<p>{tr('ยังไม่มีแผนในกลุ่มนี้','No observations in this group')}</p>:<>
 <div className="flex flex-wrap gap-4">
 <b>{tr('ปิดแล้ว','Closed')} {closed} / {sum('total')}</b>
 <b>{tr('อัตราชนะ','Win rate')} {rate(sum('wins'),closed)}</b>
 <b>{tr('สุทธิรวม','Net P&L')} {closed?f(sum('pnl'),2):'—'} USDT</b>
 <span>{tr('รอหรือกำลังติดตาม','Pending')} {sum('pending')}</span>
 <span>{tr('ไม่ได้เข้า','No entry')} {sum('skipped')}</span>
 <span>{tr('ขาดช่วง','Interrupted')} {sum('gaps')}</span>
 {sum('unknown')>0&&<span>{tr('ข้อมูลไม่ครบ','Invalid')} {sum('unknown')}</span>}</div>
 <div className="table-scroll"><table><thead><tr>
 {[tr('กรอบ','Interval'),tr('ตลาด','Regime'),tr('ปิดแล้ว','Closed'),tr('กำไร','Wins'),tr('ขาดทุน','Losses'),tr('เสมอ','Flat'),tr('อัตราชนะ','Win rate'),tr('สุทธิ USDT','Net USDT'),tr('ขาดช่วง','Gaps')].map(k=><th key={k}>{k}</th>)}
 </tr></thead><tbody>{rows.map(g=><tr key={g.scale+g.market}>
 <td>{g.scale}</td><td>{labels[g.market]??g.market}</td><td>{g.closed}</td><td>{g.wins}</td><td>{g.losses}</td><td>{g.flat}</td>
 <td>{rate(g.wins,g.closed)}</td><td>{g.closed?f(g.pnl,2):'—'}</td><td>{g.gaps}</td></tr>)}</tbody></table></div>
 <p className="hint">{tr('อัตราชนะคิดจากแผนปิดที่มีกำไรสุทธิมากกว่าศูนย์ หารด้วยแผนปิดที่มีผลครบ กลุ่มที่ปิดน้อยกว่า 30 แผนยังมีตัวอย่างน้อย','Win rate counts positive net outcomes among valid closed plans. Groups with fewer than 30 closes have limited evidence.')}</p></>}
 </section>
}
