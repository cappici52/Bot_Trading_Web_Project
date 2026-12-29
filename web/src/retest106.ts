const dayMs=86400000
export type Session106={stage:string;level:number;risk:number;market:string;cut:number;retesting:boolean}
export function complete106(bars:{time:number}[]|undefined,now:number){
  return bars?.length===60&&bars.every((b,i)=>b.time===Math.floor(now/dayMs)*dayMs-(60-i)*dayMs)
}

export function status106(session:Session106|undefined,day:number,entry:number,risk:number){
  if(!session||session.cut<day||session.cut>=day+dayMs)return 'preview'
  if(session.level!==entry||session.risk!==risk)return 'mismatch'
  if(!['range','up','strong'].includes(session.market))return 'blocked'
  return session.stage==='waiting'&&session.retesting?'pullback':session.stage
}
