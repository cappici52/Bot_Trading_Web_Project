import test from 'node:test'
import {assess,replay93,lastBookRecord} from './src/research99.ts'

test('intermittent book data keeps only dated completed totals, never exposure or quotes',()=>{
 const report={symbol:'BTCUSDT',reports:{98:{at:10,valid:30,closed:0,realized:0,gaps:1,holding:true,pending:true}}}
 const saved=lastBookRecord(undefined,report,20)
 assert.deepEqual(saved,{symbol:'BTCUSDT',at:10,closed:0,realized:0,gaps:1})
 assert.equal(lastBookRecord(saved,{...report,reports:{}},31),saved)
 assert.equal(lastBookRecord(saved,{...report,symbol:'ETHUSDT'},31),undefined)
 assert.equal(lastBookRecord(undefined,report,30),undefined)
})
import assert from 'node:assert/strict'
import { analyse, closedBars } from './src/technical.ts'
import { remaining, refreshDelay } from './src/scanExpiry.ts'

test('local plan and evidence refresh precedes short quote deadlines without extending validity',()=>{
  for(const [ttl,normal] of [[520,1400],[813,1400],[949,2500],[1812,2500]]){
    const delay=refreshDelay(ttl,normal)
    assert.ok(delay>=150 && delay+260<ttl)
  }
  assert.equal(refreshDelay(5000,1400),1400)
  assert.equal(refreshDelay(Infinity,2500),2500)
  assert.equal(refreshDelay(10,1400),150)
  const q={bid:1,ask:2,event:99,at:100,valid:110,plan:{expires:9000}}
  assert.equal(remaining(q,100,10),0)
})
import { collect, summarize } from './src/outcomes68.ts'

test('only complete closed net outcomes enter the matching asset, interval and regime',()=>{
  const entry=(state,pnl,symbol='BTCUSDT',scale='1h',market='range')=>
    ({symbol,plan:{scale,state:market},progress:{pnl},state})
  const groups=summarize([entry('CLOSED',2),entry('CLOSED',-1),entry('CLOSED',0),
    entry('CLOSED',null),entry('TRACKING',100),entry('INTERRUPTED',-1),entry('HOLD',0),
    entry('CLOSED',9,'ETHUSDT'),entry('CLOSED',9,'BTCUSDT','4h'),entry('CLOSED',9,'BTCUSDT','1h','up')])
  assert.equal(groups.length,4)
  assert.deepEqual(groups[0],{symbol:'BTCUSDT',scale:'1h',market:'range',total:7,closed:3,wins:1,
    losses:1,flat:1,pnl:1,pending:1,gaps:1,skipped:1,unknown:1})
})

test('pages cannot double count or publish incomplete evidence',async()=>{
  const page=id=>({stats:[{total:2}],journal:[{id,symbol:'ETHUSDT',plan:{state:'up',scale:'1h'},state:'HOLD',progress:{}}]})
  assert.equal((await collect(page(2),async()=>page(1)))[0].total,2)
  await assert.rejects(collect(page(2),async()=>page(2)))
  await assert.rejects(collect(page(2),async()=>({...page(1),stats:[{total:3}]})))
})

test('a scan expires on the earliest age, depth or plan limit including response time',()=>{
  const q={bid:1,ask:2,event:99,at:100,valid:9000,plan:{expires:10000}}
  assert.equal(remaining(q,5000,20),80)
  assert.equal(remaining({...q,valid:110},100,10),0)
  assert.equal(remaining({...q,plan:{expires:112}},100,11),1)
  for(const invalid of [{at:101},{event:0},{bid:3},{ask:Infinity},{valid:NaN}]){
    assert.equal(remaining({...q,...invalid},100,0),0)
  }
})

const rows = Array.from({length: 90}, (_, i) => ({time: i * 60000, open: i, low: i, high: i + 2, close: i + 1, volume: 2}))
test('groups complete UTC buckets and ignores the open minute', () => {
  assert.deepEqual(closedBars(rows, '5m', 599999), [{time: 0, open: 0, high: 6, low: 0, close: 5, volume: 10}])
  assert.equal(closedBars(rows, '15m', 900000).length, 1)
  assert.equal(closedBars(rows.filter((_, i) => i !== 82), '15m', 90 * 60000).length, 0)
})
test('Wilder smoothing, trend, 20-bar levels and insufficient history', () => {
  const a = analyse(rows)
  assert.equal(a.rsi[0].time, 14 * 60000)
  assert.equal(a.rsi[0].value, 100)
  assert.ok(Math.abs(a.atr - 2) < 1e-8)
  assert.equal(a.trend, 'Bullish')
  assert.equal(a.support, 70)
  assert.equal(a.resistance, 91)
  assert.equal(analyse(rows.slice(0, 14)).atr, null)
  assert.equal(analyse([]).trend, null)
})

import {scan} from './src/scan.ts'
const at = 100 * 3600000
const sample = analyse(rows.map((bar, i) => ({...bar, time: (10+i)*3600000, low: 90, high:110, open:99,close:100})))
const coin = {symbol:'BTCUSDT',provider:'Binance',currency:'USDT',feed_state:'REALTIME',
  quote:{received_at:at,bid:91,ask:91.01},limits:{minimum:.01,maximum:100,step:.01,tick:.01,notional:5}}
const desk = {positions:[],accounts:[{currency:'USDT',available:1000,cash:1000,equity:1000}],
  settings:{slippage_bps:3,fee_bps:10,spread_bps:4,risk_per_trade_pct:1,allocation_pct:10,max_positions:3,max_exposure_pct:50}}
test('scenario direction, score and position risk cap', () => {
  const plans = scan(coin,desk,{...sample,atr:4},'1h',at)
  assert.equal(plans.length,4)
  for(const p of plans) {
    assert.equal(p.tp1-p.entry,p.entry-p.stop)
    assert.equal(p.tp2-p.entry,2*(p.entry-p.stop))
    assert.equal(p.score,p.checks.filter(c=>c.pass).reduce((s,c)=>s+c.weight,0))
    assert.equal(p.expires,at+3600000)
    if(p.side==='SELL') assert.equal(p.quantity,null)
    else assert.ok(p.loss > 0 && p.loss <= 10 && p.entry*p.quantity<=100)
  }
})

test('Phase 99 builds unique scenarios from fresh closed bars only',()=>{
  const live={...coin,status:'Live',data_age_ms:20}
  const data={...sample,trend:'Bullish',atr:4}
  const plans=scan(live,desk,data,'1h',at,true)
  assert.equal(plans.length,8)
  assert.equal(new Set(plans.map(x=>x.id)).size,8)
  assert.ok(plans.filter(p=>p.side==='SELL').every(p=>!p.quantity&&p.tp3<p.tp2))
  assert.ok(plans.filter(p=>p.side==='BUY').every(p=>p.tp3>p.tp2))
  assert.deepEqual(scan({...live,status:'Unavailable'},desk,data,'1h',at,true),[])
  assert.deepEqual(scan(live,desk,data,'1h',at+5001,true),[])
  assert.deepEqual(scan(live,desk,{...data,bars:data.bars.slice(-14)},'1h',at,true),[])
})

test('Phase 99 separates evidence by action and checks all six sources',()=>{
 const p={side:'BUY',kind:'BUY_ZONE_1',ratio:2,quantity:1}
 const data={rule:'89-stronger',market:'range',relative:true,valid:200,reports:{
  93:{HOLD:[{mode:'zone',target:2,closed:31,stress:-1}]},
  94:{failed:true},95:{stress:-1,worst:0},96:{count:10,pnl:1},
  97:{normal:1,stress:-1},98:{closed:50,realized:10,valid:90}}}
 assert.deepEqual(replay93(data,'WAIT_CONFIRM'),[])
 const result=assess(p,data,100,'HOLD')
 assert.equal(result.match,true)
 assert.deepEqual(result.reasons.map(r=>r.slice(0,2)),['93','94','95','96','97','98'])
 assert.equal(assess(p,{...data,relative:false},100).match,false)
 assert.equal(assess(p,data,200).match,false)
})
test('scanner rejects stale inputs, missing access and orders on halt', () => {
  for (const input of [{...coin,quote:null},{...coin,limits:null},{...coin,feed_state:'STALE'}])
    assert.deepEqual(scan(input,desk,sample,'1h',at),[])
  assert.deepEqual(scan(coin,desk,sample,'1h',at+5001),[])
  assert.deepEqual(scan(coin,desk,sample,'15m',at),[])
  assert.ok(scan(coin,{...desk,halted:true},sample,'1h',at).every(p=>p.quantity===null))
})
test('breached BUY stops never display a size or confirmation', () => {
  const quote = {received_at:at, bid:80, ask:80.01}
  const buys = scan({...coin,quote},desk,{...sample,atr:4},'1h',at).filter(p=>p.side==='BUY')
  assert.equal(buys.length,2)
  assert.ok(buys.every(p=>p.invalid && !p.confirmed && p.quantity===null))
})

import { correlation } from './src/technical.ts'
test('correlation requires aligned contiguous observations', () => {
  const a = rows.map((r,i)=>({...r,time:i*3600000}))
  assert.equal(correlation(a,a),1)
  assert.equal(correlation(a,a.slice(0,-1)),null)
  assert.equal(correlation(a,a.map(r=>({...r,close:3}))),null)
})

import { structure, patterns, efficiency } from './src/technical.ts'
test('closed price structure, gap fill and directional efficiency', () => {
  assert.equal(structure(rows), 'Higher high and low')
  assert.equal(efficiency(rows),1)
  assert.equal(efficiency([]),null)
  const gap = [...rows.slice(0,2),rows[10]]
  assert.equal(patterns(gap).gaps.length,1)
  assert.equal(patterns([...gap,rows[0]]).gaps.length,0)
  assert.equal(patterns([]).sweep,'Unavailable')
})

import { probability, confirms } from './src/evidence61.ts'
import { period } from './src/scan.ts'

test('scanner gates probability on calibration and local sample size',()=>{
 const bin={bucket:5,n:30,actual:.5,pred:.5}
 const model={checked:true,weights:[1],intercept:0,bins:[bin]}
 assert.equal(probability({model},[0]),.5)
 bin.n=29
 assert.equal(probability({model},[0]),null)
 bin.n=50
 model.checked=false
 assert.equal(probability({model},[0]),null)
 assert.deepEqual(Object.keys(period),['5m','15m','1h','4h','1d'])
})
test('five minute setup requires closed one minute confirmation before expiry',()=>{
 const p={frame:'5m',side:'BUY',entry:100,risk:2,distance:.1,expires:300000}
 const bars=[{time:0,open:101,close:99},{time:60000,open:99,close:101,low:98,high:102}]
 assert.equal(confirms(p,bars,120000,period['5m']),true)
 assert.equal(confirms(p,bars,119999,period['5m']),false)
 assert.equal(confirms(p,bars,300000,period['5m']),false)
})

import {priceDigits} from './src/priceDigits.ts'
test('research quote precision also applies to chart titles',()=>{
 assert.deepEqual(['DOGEUSDT · 1h','ADAUSDT','NEARUSDT','BTCUSDT'].map(priceDigits),[5,4,3,2])
})

import {complete106,status106} from './src/retest106.ts'
test('Retest chart rejects gaps, future bars and wrong sessions',()=>{
 const d=86400000, day=60*d
 const bars=Array.from({length:60},(_,i)=>({time:i*d}))
 assert.ok(complete106(bars,day))
 assert.ok(!complete106(bars,day-d))
 bars[17].time+=d
 assert.ok(!complete106(bars,day))
 const s={cut:day,stage:'waiting',market:'range',level:100,risk:5,retesting:true}
 assert.equal(status106(s,day,100,5),'pullback')
 assert.equal(status106(s,day+d,100,5),'preview')
 assert.equal(status106(s,day,101,5),'mismatch')
 assert.equal(status106({...s,market:'down'},day,100,5),'blocked')
})
