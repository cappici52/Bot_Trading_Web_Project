import test from 'node:test'
import assert from 'node:assert/strict'
import {dailyPlan,focusSymbol,queueWindow} from './src/daily92.ts'

function report(){
 const plan={style:'day',score:80,action:'WAIT_CONFIRM',blocks:[],expires:200,
  entry:100,stop:95,targets:[105,110,115],units:2,zone:[99,100],investment:200.3,risk:10.6,profits:[9.4,19.4,29.4]}
 return {at:100,paused:false,symbols:['BTC','ETH'],queue:[],
  scans:{BTC:{plan},ETH:{plan:{...plan,score:95,action:'HOLD',blocks:['news']}}}}
}
test('no recommendation from a score or from a missing or paused scan',()=>{
 const d=report()
 assert.equal(focusSymbol(d),'BTC')
 assert.equal(dailyPlan(d,'BTC').state,'preview')
 assert.equal(dailyPlan(d,'ETH').state,'HOLD')
 delete d.scans.BTC
 assert.equal(dailyPlan(d,'BTC'),undefined)
 d.paused=true
 assert.equal(focusSymbol(d),undefined)
})
test('queued levels stay fixed while live blockers and expiration apply',()=>{
 const d=report()
 const item={symbol:'BTC',plan:{...d.scans.BTC.plan,expires:120,entry:99},state:'WAIT_CONFIRM',progress:{}}
 d.queue.push(item)
 assert.equal(dailyPlan(d,'BTC').entry,99)
 assert.equal(dailyPlan(d,'BTC').state,'WAIT_CONFIRM')
 d.scans.BTC.plan.blocks=['news']
 assert.equal(dailyPlan(d,'BTC').state,'HOLD')
 assert.equal(queueWindow(item,110),10)
 d.at=120
 assert.equal(dailyPlan(d,'BTC'),undefined)
})
test('tracked fill includes entry slippage once and overrides expired entry and original stop',()=>{
 const d=report()
 const item={symbol:'ETH',plan:{...d.scans.ETH.plan,expires:90},state:'TRACKING',progress:{entry:99,stop:101,until:160}}
 d.queue.push(item)
 const p=dailyPlan(d,'ETH')
 assert.equal(focusSymbol(d),'ETH')
 assert.equal(p.state,'TRACKING')
 assert.equal(p.stop,101)
 assert.ok(Math.abs(p.stopNet-2*(101*.9995*.999-99*1.001))<1e-9)
 assert.ok(Math.abs(p.profits[2]-2*(115*.9995*.999-99*1.001))<1e-9)
 d.at=160
 assert.equal(dailyPlan(d,'ETH'),undefined)
 item.state='EXIT_PENDING'
 assert.equal(dailyPlan(d,'ETH').state,'EXIT_PENDING')
 delete item.progress.entry
 assert.equal(dailyPlan(d,'ETH'),undefined)
})
