import type {Report} from './Planner35'

type Item=Report['queue'][number]
export function queueWindow(item:Item|undefined,now:number){
 if(!item||item.state==='EXIT_PENDING')return Infinity
 const deadline=item.state==='TRACKING'?item.progress.until:item.state==='WAIT_CONFIRM'?item.plan.expires:undefined
 return (deadline??0)-now
}

// Only the observer can confirm an entry. A fresh scan alone is a preview.
export function dailyPlan(data:Pick<Report,'scans'|'queue'|'paused'|'at'>,symbol:string){
 const scan=data.scans[symbol],item=data.queue.find(x=>x.symbol===symbol)
 if(data.paused||!scan||!(queueWindow(item,data.at)>0))return
 const plan=item?.plan??scan.plan
 const active=item?.state==='TRACKING'||item?.state==='EXIT_PENDING'
 const entry=active?item.progress.entry:plan.entry
 const stop=active?item.progress.stop:plan.stop
 if(!entry||!stop||![entry,stop,plan.units,...plan.zone,...plan.targets].every(x=>Number.isFinite(x)&&x>0))return
 const blocked=scan.plan.blocks.length>0||scan.plan.action!=='WAIT_CONFIRM'||scan.plan.style!==plan.style
 const state=active?item.state:blocked?'HOLD':item?'WAIT_CONFIRM':'preview'
 // journal35 stores the entry including slippage but before fees.
 const investment=active?entry*plan.units*1.001:plan.investment
 const net=(price:number)=>price*.9995*.999*plan.units-investment
 return {symbol,scan,item,plan,state,active,entry,stop,investment,
  profits:active?plan.targets.map(net):plan.profits,stopNet:active?net(stop):-plan.risk,
  rank:active?4:item&&!blocked?3:!blocked?2:1}
}

export function focusSymbol(data:Report){
 return data.symbols.map(s=>dailyPlan(data,s)).filter(x=>x!==undefined)
  .sort((a,b)=>b.rank-a.rank||b.scan.plan.score-a.scan.plan.score)[0]?.symbol
}
