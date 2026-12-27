import type {Bar} from './api'
import type {Setup} from './scan'

export type Evidence = {train:number;cal:number;n:number;wins:number;mean:number|null;qualified?:boolean
 model:null|{weights:number[];intercept:number;checked:boolean;bins:{bucket:number;n:number;actual:number;pred:number}[]}}
export type Report61 = {version:number;frames:Record<string,Record<string,Evidence>>}

export function probability(r:Evidence|undefined, inputs:number[]){
 const m=r?.model
 if(!m?.checked||inputs.length!==m.weights.length)return null
 const p=1/(1+Math.exp(-m.weights.reduce((a,w,i)=>a+w*inputs[i],m.intercept)))
 const bin=m.bins.find(b=>b.bucket===Math.min(9,Math.floor(p*10)))
 return bin&&bin.n>=30&&Math.abs(bin.actual-bin.pred)<=.05?p:null
}

export function confirms(p:Setup,bars:Bar[],now:number,width:number){
 const step=p.frame==='5m'?60000:300000
 const last=bars.at(-1),prev=bars.at(-2)
 if(!last||!prev||last.time!==Math.floor(now/step)*step-step||prev.time!==last.time-step||
    last.time<=p.expires-width||last.time+step>=p.expires||now>=p.expires)return false
 const sign=p.side==='BUY'?1:-1
 return last.low<=p.entry+.25*p.risk&&last.high>=p.entry-.25*p.risk&&
  sign*(last.close-last.open)>0&&sign*(prev.close-prev.open)<0&&
  sign*(last.close-prev.open)>=0&&sign*(last.open-prev.close)<=0&&
  sign*(last.close-p.entry)>=0&&p.distance<=p.risk/2
}
