import type {Setup} from './scan'
import type {use101} from './Phase101'
import {useLocale} from './locale'
import {status106} from './retest106'
import {priceDigits} from './priceDigits'

type Risk={n:number;net:number;longest:number;removeToZero:number;without:Record<string,number|null>}
type Year={n:number;net:number;gross:number;wins:number;contribution:Record<string,number>}
export type Audit106={overall:Risk;coins:Record<string,Risk & {contribution:number}>;years:Record<string,Year>}

export function Phase106({data,symbol,plan,active,toggle,now}:{data:ReturnType<typeof use101>;symbol:string;plan?:Setup;active:boolean;toggle:()=>void;now:number}){
 const {language,format}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const pct=(x:number|null)=>x==null?'—':format(x*100,3)+'%'
 const price=(x:number)=>format(x,priceDigits(symbol))
 const audit=data?.phase106
 const labels:Record<string,string>={
  preview:tr('ตัวอย่าง','Preview'),waiting:tr('รอทะลุแนวต้าน','Await breakout'),pullback:tr('รอย่อ','Await retest'),
  ready:tr('รอราคาใหม่','Await quote'),open:tr('เปิดจำลอง','Paper open'),closing:tr('กำลังปิด','Closing'),
  closed:tr('ปิดแล้ว','Closed'),gap:tr('ข้อมูลขาดช่วง','Gap'),expired:tr('หมดอายุ','Expired'),
  overlap:tr('ซ้อนแผนเดิม','Overlap'),blocked:tr('BTC ไม่ผ่าน','BTC blocked'),mismatch:tr('ระดับเปลี่ยน','Levels changed')}
 const trial=data?.phase105
 const day=Math.floor(now/86400000)*86400000
 const age=now-(data?.phase103?.at??0)
 const fresh=trial?.running&&age>=0&&age<30000
 const market=fresh?data?.phase103?.symbols[symbol]?.gate.market:undefined
 const eligible=market&&['range','up','strong'].includes(market)
 return <section className="panel panel-pad lab100">
  <div className="desk-row"><strong>106 · Retest + BTC · 1D · {symbol}</strong>
    <button aria-pressed={active} disabled={!plan&&!active} onClick={toggle}>{active?tr('ซ่อนเส้น','Hide levels'):tr('ดูแผนบนกราฟ','Plot on chart')}</button>
    <span className="hint">{tr('ตัวอย่างวิจัย · ไม่มีคำสั่งซื้อ','Research preview · No orders')}</span></div>
  {plan?<><div className="desk-row">
    <span className="gold">{tr('ระดับเข้า','Entry level')} {price(plan.entry)}</span>
    <span className="negative">SL {price(plan.stop)}</span><span className="positive">TP 2R {price(plan.tp2)}</span>
    <span>{tr('จำนวนจำลอง','Illustrative size')} {eligible&&plan.quantity?format(plan.quantity,8)+' '+symbol.replace(/USDT$/,''):'—'}</span>
    <span>BTC · {market??'—'}</span></div>
    <div className="desk-row hint">{['07','12'].map(s=><span key={s}>{s}:00 · {fresh?labels[status106(trial?.current?.[symbol+'/'+s],day,plan.entry,plan.risk)]:'—'}</span>)}
     {plan.invalid&&<span className="negative">{tr('ราคาต่ำกว่าหรือเท่าจุดหยุด','At or below stop')}</span>}</div></>:<p>{tr('รอราคาสดและแท่งวันปิดครบ 60 แท่ง','Awaiting a fresh quote and 60 closed days')}</p>}
  <details><summary>{tr('ความเสี่ยงและที่มาของกำไรย้อนหลัง','Historical risk and sources of returns')}</summary>
   {audit?<><p>{tr('ขาดทุนติดกันสูงสุดเมื่อเรียงตามเวลาปิด','Longest losing run by exit time')} {audit.overall.longest} · {tr('ตัดรายการกำไรสูงสุดจนสุทธิไม่บวก','Top wins removed to eliminate gains')} {audit.overall.removeToZero}/{audit.overall.n}</p>
    <div className="desk-row">{Object.entries(audit.overall.without).map(([n,v])=><span key={n}>{tr('ตัดกำไรสูงสุด','Drop top')} {n} · {pct(v)}</span>)}</div>
    <p className="hint">{tr('ค่าเฉลี่ยต่อเทรด · แถว 7 เดือนใช้เฉพาะ ม.ค.–ก.ค. หลังสะสมข้อมูล · ปี 2025 ถึง ก.ค. เท่านั้น','Per trade · Seven-month rows cover Jan–Jul after warm-up · 2025 ends in July')}</p>
    <div className="rank100"><table><thead><tr>{[tr('ปี','Year'),'N',tr('ชนะ','Win'),tr('ก่อนหัก','Gross'),tr('สุทธิ','Net'),tr('ออกข้าง','Range'),tr('ขึ้น','Up'),tr('ขึ้นแรง','Strong')].map(k=><th key={k}>{k}</th>)}</tr></thead>
     <tbody>{Object.entries(audit.years).map(([k,x])=><tr key={k}><td>{k.replace(' H7',tr(' ม.ค.–ก.ค.',' Jan–Jul'))}</td><td>{x.n}</td><td>{pct(x.wins/x.n)}</td><td>{pct(x.gross)}</td><td>{pct(x.net)}</td>{['range','up','strong'].map(m=><td key={m}>{pct(x.contribution[m])}</td>)}</tr>)}</tbody></table></div>
    <p className="hint">{tr('สามช่องสุดท้ายรวมกันเป็นสุทธิของช่วงนั้น ส่วนร่วมเหรียญรวมกันเป็นค่าเฉลี่ยทุกเทรด ไม่ใช่ผลตอบแทนพอร์ต','Last three columns sum to period net. Coin contributions sum to the pooled trade mean. Paths can overlap.')}</p>
    <div className="rank100"><table><thead><tr>{[tr('เหรียญ','Coin'),'N',tr('สุทธิ','Net'),tr('ส่วนร่วม','Contribution'),tr('แพ้ติดกันสูงสุด','Longest losing run'),tr('ตัดดีที่สุด 5 ครั้ง','Drop best five')].map(x=><th key={x}>{x}</th>)}</tr></thead>
    <tbody>{Object.entries(audit.coins).map(([s,r])=><tr key={s}><td className={symbol===s?'gold':''}>{s}</td><td>{r.n}</td><td>{pct(r.net)}</td><td className={r.contribution>0?'positive':'negative'}>{pct(r.contribution)}</td><td>{r.longest}</td><td>{pct(r.without['5'])}</td></tr>)}</tbody></table></div>
   </>:<p>{tr('รอรายงาน','Report unavailable')}</p>}
  </details>
 </section>
}
