import {useLocale} from './locale'

type Score={n:number;wins:number;net:number|null;double:number|null;stopped:number}
type Pair={base:Score;kept:Score}
type Gate={allowed:boolean;reasons:string[];volume?:number;buy?:number;strength?:number;market?:string;n?:number;mean?:number}
export type Audit={at:number;cut:number;symbols:Record<string,Pair & {gate:Gate}>;history:Record<string,Pair & {qualified:boolean}>}

export function dailyGate(data:Audit|undefined,symbol:string,now:number){
 const age=now-(data?.at??0)
 if(!data||age<0||age>30000||now>=data.cut+86400000)return undefined
 return data.symbols[symbol]?.gate
}

export function Breakout103({data,symbol,now}:{data?:Audit;symbol:string;now:number}){
 const {language,format}=useLocale()
 const tr=(th:string,en:string)=>language==='th'?th:en
 const pct=(x?:number|null)=>x==null?'—':format(x*100,3)+'%'
 const g=dailyGate(data,symbol,now)
 const labels:Record<string,string>={
  missing:tr('ข้อมูลไม่พร้อม','Unavailable'),btc:tr('BTC ลงหรือผันผวนสูง','BTC falling or volatile'),
  volume:tr('ปริมาณต่ำกว่าค่าเฉลี่ย','Below average volume'),buy:tr('แรงซื้อไม่เกินครึ่ง','Buy share ≤ 50%'),
  wick:tr('ราคาปิดไม่อยู่ใน 25% บน','Weak close'),decay:tr('สุทธิ 20 ครั้งล่าสุดไม่เป็นบวก','Last 20 net ≤ 0'),
  warmup:tr('รอผลปิด','Collecting closes')+' '+(g?.n??0)+'/20'
 }
 const live=data?.symbols[symbol]
 return <details className="panel panel-pad lab100">
  <summary>103 · {symbol} · 1d/BREAKOUT · {g?.allowed?tr('ผ่านตัวกรองเพื่อวิจัย','Research filter passed'):
    tr('พัก','Paused')+' · '+(g?.reasons??['missing']).map(k=>labels[k]).join(' · ')}</summary>
  {g?.market&&<p>BTC · {g.market}　{tr('ปริมาณเทียบ 20 วัน','Relative volume')} {format(g.volume??0,2)}×　{tr('สัดส่วนซื้อเชิงรุก','Taker buy share')} {pct(g.buy)}　{tr('ตำแหน่งปิด','Close in range')} {pct(g.strength)}　{tr('สุทธิเฉลี่ยล่าสุด','Rolling net')} {pct(g.mean)}</p>}
  <p className="hint">{tr('ประเมินจากแท่งวันปิดแล้ว ติดตามทุกแผนคู่ขนาน ไม่มีคำสั่งซื้อขาย','Uses closed daily candles. Continues tracking every scenario. No orders.')}</p>
  {live&&<p>{tr('ผลสดหลังเริ่ม 103 · ก่อน / หลังกรอง (ครั้ง)','Forward from 103 · Base / filtered (count)')}　{pct(live.base.net)} ({live.base.n}) / {pct(live.kept.net)} ({live.kept.n})</p>}
  <p>{tr('ย้อนหลัง ม.ค. 2022 – ก.ค. 2025 · ใช้ข้อมูลเดิม ตัด 20 ครั้งแรกของแต่ละเหรียญออกทั้งสองกลุ่ม','Reused Jan 2022 – Jul 2025 replay · Both groups exclude the first 20 closes per coin')}</p>
  <div className="rank100"><table><thead><tr>{[tr('เหรียญ','Coin'),tr('เดิม','Base N'),tr('สุทธิเดิม','Base net'),tr('คงเหลือ','Kept'),tr('ชนะ','Wins'),tr('ชน SL','SL hits'),tr('สุทธิ/ครั้ง','Mean net'),'2×',tr('เกณฑ์ย้อนหลัง','Replay gate')].map(x=><th key={x}>{x}</th>)}</tr></thead>
  <tbody>{Object.entries(data?.history??{}).map(([s,{base,kept,qualified}])=><tr key={s}>
   <td className={s===symbol?'gold':''}>{s}</td><td>{base.n}</td><td>{pct(base.net)}</td><td>{kept.n}</td>
   <td>{kept.wins}</td><td>{kept.stopped}</td><td>{pct(kept.net)}</td><td>{pct(kept.double)}</td>
   <td>{qualified?tr('ผ่าน','Passed'):tr('ไม่ผ่าน','Failed')}</td></tr>)}</tbody></table></div>
  {!data?.history?.[symbol]&&<p>{labels.missing}</p>}
 </details>
}
