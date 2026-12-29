import type { Setup } from './scan'

type Replay={mode:string;target:number|null;closed:number;net:number;stress:number}
export type Research={
 symbol:string;valid:number;market:string|null;rule:string|null;relative:boolean|null
 reports:{
  93?:Record<string,Replay[]>
  94?:{positive:number;windows:number;failed:boolean}
  95?:{worst:number;stress:number;dd:number;buys:number}
  96?:{count:number;wins:number;pnl:number}
  97?:{windows:number;normal:number;stress:number}
  98?:{at:number;valid:number;closed:number;realized:number;holding:boolean;pending:boolean;gaps:number}
 }
}

// Completed observations are historical. Never retain market or position fields here.
export type BookRecord={symbol:string;at:number;closed:number;realized:number;gaps:number}
export function lastBookRecord(previous:BookRecord|undefined,data:Research,now:number){
 const current=data.reports[98]
 const prior=previous?.symbol===data.symbol?previous:undefined
 if(!current||!(current.valid>now&&current.at<=now)||current.at<=(prior?.at??0))return prior
 const {at,closed,realized,gaps}=current
 return {symbol:data.symbol,at,closed,realized,gaps}
}

// Context is a caution filter only. No portfolio result is an individual setup win rate.
export function assess(p:Setup,data:Research|undefined,now:number,action?:string){
 const reasons:string[]=[]
 const zone=p.kind.startsWith('BUY_ZONE')
 const range=zone||p.kind==='MEAN_REVERSION'
 const match=data?.rule==='89-stronger'?range&&data.relative===true:
   data?.rule==='73-stop5'||data?.rule==='75-full'?p.kind==='SWING'||p.kind==='TREND'||p.kind==='BREAKOUT':false
 if(p.invalid)reasons.push('Outside stop')
 if(p.ratio<=1)reasons.push('Thin after costs')
 if(p.side==='SELL')return {reasons:[...reasons,'Downside watch only'],match:false}
 if(!p.quantity)reasons.push('Size unavailable')
 if(!data||data.valid<=now||!data.market)return {reasons:[...reasons,'Missing context'],match:false}
 if(!data.rule)reasons.push('96 · Risk off')
 else if(!match)reasons.push('96 · Different setup')
 const r=data.reports
 const exit=replay93(data,action).find(x=>x.mode==='zone'&&x.target===2)
 if(!exit||exit.stress<=0)reasons.push('93 · Zone TP2 unproven')
 if(data.rule){
  if(!r[94]||!r[95]||!r[96])reasons.push('Missing context')
  if(r[94]&&(r[94].failed||r[94].positive<r[94].windows))reasons.push('94 · Mixed archive')
  if(r[95]&&Math.min(r[95].stress,r[95].worst)<=0)reasons.push('95 · Cost risk')
  if(r[96]&&(r[96].count<30||r[96].pnl<=0))reasons.push('96 · Weak history')
 }
 if(!r[97]||Math.min(r[97].normal,r[97].stress)<=0)reasons.push('97 · Earlier risk')
 const live=r[98]
 if(!live||live.valid<=now||live.closed<30||live.realized<=0)reasons.push('98 · Unproven')
 if(live&&live.valid>now&&(live.holding||live.pending))reasons.push('98 · Existing exposure')
 return {reasons,match}
}

export function replay93(data:Research|undefined,action?:string){
 const rows=action?data?.reports[93]?.[action]:undefined
 if(!Array.isArray(rows))return []
 return rows.filter(r=>r.closed>=30).sort((a,b)=>b.stress-a.stress)
}
