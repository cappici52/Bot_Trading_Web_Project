type Quote={at:number;valid:number;bid:number;ask:number;event:number;plan:{expires:number}}

// Poll the loopback snapshot early enough for another scan and a round trip.
// This never changes the deadline used to remove expired data.
export function refreshDelay(ttl:number,normal:number){
 if(!Number.isFinite(ttl)||ttl<=0)return normal
 return Math.min(normal,Math.max(150,Math.floor(ttl*.4)))
}

// Only shorten the server's eligibility window, including time spent fetching.
export function remaining(scan:Quote,at:number,elapsed:number){
 if(!(scan.bid>0&&scan.ask>=scan.bid&&Number.isFinite(scan.ask)&&scan.event>0&&
      Number.isFinite(scan.event)&&scan.at<=at&&elapsed>=0))return 0
 const ttl=Math.min(scan.at+5000,scan.valid,scan.plan.expires)-at-elapsed
 return Number.isFinite(ttl)&&ttl>0?ttl:0
}
