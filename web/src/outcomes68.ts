export type Observation={
 id:number;symbol:string;state:string;plan:{scale:string;state:string};progress:{pnl?:number}
}
export type Group={
 symbol:string;scale:string;market:string;total:number;closed:number;wins:number;losses:number;
 flat:number;pnl:number;pending:number;gaps:number;skipped:number;unknown:number
}

export function summarize(rows:Observation[]){
 const groups=new Map<string,Group>()
 for(const {symbol,plan,state,progress} of rows){
  const scale=plan.scale,market=plan.state,key=[symbol,scale,market].join('/')
  const g=groups.get(key)??{symbol,scale,market,total:0,closed:0,wins:0,losses:0,flat:0,
   pnl:0,pending:0,gaps:0,skipped:0,unknown:0}
  g.total++
  const net=progress.pnl
  if(state==='CLOSED'&&typeof net==='number'&&Number.isFinite(net)){
   g.closed++;g.pnl+=net
   if(net>0)g.wins++
   else if(net<0)g.losses++
   else g.flat++
  }else if(state==='INTERRUPTED')g.gaps++
  else if(['WAIT_CONFIRM','TRACKING','EXIT_PENDING'].includes(state))g.pending++
  else if(['HOLD','EXPIRED','CANCELLED'].includes(state))g.skipped++
  else g.unknown++
  groups.set(key,g)
 }
 return [...groups.values()].sort((a,b)=>b.closed-a.closed||b.total-a.total)
}

type Page={journal:Observation[];stats:{total:number}[]}
export async function collect(first:Page,read:(offset:number)=>Promise<Page>){
 const total=first.stats.reduce((n,x)=>n+x.total,0)
 const rows=new Map<number,Observation>()
 let page=first
 for(let offset=0;offset<total;){
  if(!page.journal.length||page.stats.reduce((n,x)=>n+x.total,0)!==total)
   throw Error('Journal changed')
  for(const item of page.journal)rows.set(item.id,item)
  offset+=page.journal.length
  if(offset<total)page=await read(offset)
 }
 if(rows.size!==total)throw Error('Incomplete journal')
 return summarize([...rows.values()])
}
