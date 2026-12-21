import { ListChecks } from 'lucide-react'
import { useEffect, useState } from 'react'
import { type Asset, type TradePlan as Plan } from './api'
import { useLocale } from './locale'

export function TradePlan({ asset, offline, mode, auto, halted, trend }: {
  asset: Asset; offline:boolean; mode?:string; auto:boolean; halted:boolean; trend?:string|null
}) {
  const { t, format, timestamp } = useLocale()
  const plan = asset.trade_plan
  const [expired, setExpired] = useState<Plan>()
  useEffect(() => {
    if (!plan || !asset.quote) return
    const until=plan.action==='WAIT'?asset.quote.received_at+5000:plan.expires_at??asset.quote.received_at+5000
    const timer = window.setTimeout(() => setExpired(plan), Math.max(0,until-Date.now()))
    return () => window.clearTimeout(timer)
  }, [plan,asset.quote])

  const now=Date.now()
  const live=!offline && !halted && asset.feed_state==='REALTIME' && asset.quote &&
    asset.quote.received_at<=now && now-asset.quote.received_at<5000 && plan!==expired
  const current = live && plan && plan.action !== 'WAIT' && (plan.expires_at??Infinity)>now &&
    plan.valid_for_ms > 0 ? plan : null
  const signal=live && asset.signal?.timeframe==='1h' &&
    asset.signal.time===Math.floor(now/3600000)*3600000-3600000 ? asset.signal : null
  const evidence=signal && asset.plan_evidence
  const ci=evidence?.ci
  const strength=!ci?'Insufficient history':ci[0]>0?'Positive interval':ci[1]<0?'Negative interval':'Inconclusive interval'
  const depth=live && asset.liquidity && asset.liquidity.valid_until>now ? asset.liquidity : null
  const flow=depth?.flow && depth.flow.minute===Math.floor(now/60000)*60000-60000 ? depth.flow:null
  const fed=asset.context?.risk
  const noHolding=plan?.action==='WAIT' && plan.reason==='The latest hourly signal does not call for a buy.'
  const flowView=depth && flow ? (depth.imbalance>0 && flow.delta>0?'Both support buying':
    depth.imbalance<0 && flow.delta<0?'Both oppose buying':'No clear agreement') : null
  const message = offline ? 'Live connection interrupted. Reconnecting…' :
    plan?.action === 'WAIT' ? plan.reason : 'Waiting for a fresh trade plan.'
  const price = (value: number) => `${format(value, current?.price_digits)} ${asset.currency}`
  return <section className="panel" aria-labelledby="trade-plan-title">
    <div className="panel-heading"><ListChecks size={17} aria-hidden="true" />
      <h2 id="trade-plan-title">{t('Paper trade plan')} · {asset.symbol}</h2>
      <span className={`tag ms-auto ${current?.action === 'BUY' ? 'tag-live' : ''}`}>{t(current?.action==='HOLD'?'Hold position':current?.action ?? 'WAIT')}</span>
    </div>
    <div className="panel-pad">
      <div className="flex gap-2 items-center flex-wrap">
        <strong>{t(current?.reason ?? message)}</strong>
        {mode && <span className="tag">{t(halted?'HALTED':mode)}</span>}
        {!auto && <span className="hint">{t('Automatic signals off')}</span>}
      </div>
      {current && <>
        <dl className="trade-plan-levels">
          {current.action === 'SELL' && current.sell_price != null && current.sell_quantity != null && <>
            <div><dt>{t('Estimated sell price')}</dt><dd>{price(current.sell_price)}</dd></div>
            <div><dt>{t('Quantity to sell')}</dt><dd>{format(current.sell_quantity, 8)}</dd></div>
          </>}
          <div><dt>{t(current.action === 'BUY' ? 'Estimated buy price' : 'Average entry')}</dt><dd>{price(current.entry)}</dd></div>
          <div><dt>{t(current.action === 'BUY' ? 'Quantity to buy' : 'Quantity held')}</dt><dd>{format(current.quantity, 8)}</dd></div>
          {current.total != null && <div><dt>{t('Estimated total with fee')}</dt><dd>{price(current.total)}</dd></div>}
          <div><dt>{t('Stop loss price')}</dt><dd>{price(current.stop_loss)}</dd></div>
          <div><dt>{t('Take profit price')}</dt><dd>{price(current.take_profit)}</dd></div>
          {current.trailing_stop != null && <div><dt>{t('Trailing stop price')}</dt><dd>{price(current.trailing_stop)}</dd></div>}
          {current.net_at_stop!=null && <div><dt>{t('Net at active stop')}</dt><dd>{price(current.net_at_stop)}</dd></div>}
          {current.net_at_target!=null && <div><dt>{t('Net at target')}</dt><dd>{price(current.net_at_target)}</dd></div>}
        </dl>
        <p className="hint">{t('Quote at {time}. Estimated prices may change before a simulated fill.', { time: timestamp(current.quote_time) })}</p>
        <p className="hint">{t('Exit estimates include fees and slippage. Gaps or partial fills can change the result.')}</p>
        {current.action === 'BUY' && <p className="hint mt-2">{t('Preview only. Automatic buys require a new hourly close with the bot running and automation enabled.')}</p>}
        {current.action !== 'BUY' && mode === 'STOPPED' && <p className="hint mt-2">{t('Protective exits are paused while the bot is stopped.')}</p>}
      </>}
      {signal && <div className="grid gap-4 mt-3 lg:grid-cols-3">
        <div className="grid content-start gap-1">
          <strong>{t('Buy checks')} · 1h · {t(signal.regime)}</strong>
          {(signal.entry_checks??[]).map(c=><p className="hint" key={c.rule}>
            <b className={c.passed?'positive':'gold'}>{c.passed?'✓':'×'}</b> {t(c.rule)}</p>)}
          <p className="hint">{t('Next hourly close')} · {timestamp(signal.time+7200000)}</p>
          {signal.action==='SELL' && noHolding ?
            <p className="hint">{t('Hourly sell signal, but there is no position to sell.')}</p> :
            signal.signal_reasons?.map(r=><p className="hint" key={r}>{t(r)}</p>)}
        </div>
        <div className="grid content-start gap-1">
          <strong>{t('Context only')}</strong>
          {trend && <p className="hint">4h · {t(trend)}</p>}
          {flowView && <p className="hint">{t(flowView)}</p>}
          <p className="hint">{depth?t(depth.imbalance>0?'More resting bids':depth.imbalance<0?'More resting asks':'Balanced book'):t('Order book unavailable')}</p>
          <p className="hint">{flow?t(flow.delta>0?'More aggressive buys':flow.delta<0?'More aggressive sells':'Balanced trades'):t('Waiting for a closed 1m volume update')}</p>
          {(flow?.z??0)>=3 && <p className="gold">{t('Unusual flow')}</p>}
          <p className={fed==='Meeting today or tomorrow'||fed==='Recent Fed release'?'gold':'hint'}>Fed · {t(fed??'Unavailable')}</p>
        </div>
        <div className="grid content-start gap-1">
          <strong>{t('Comparable bot entries')}</strong>
          {evidence ? <>
            <span className={ci&&ci[0]>0?'positive':ci&&ci[1]<0?'negative':'gold'}>{t(strength)}</span>
            <p className="hint">{t('Closed')} {evidence.count} · {t('Entry days')} {evidence.days}</p>
            {evidence.count>0 && <>
              <p className="hint">{t('Win / flat / loss')} · {evidence.wins} / {evidence.count-evidence.wins-evidence.losses} / {evidence.losses}</p>
              <p className="hint">{t('Net per trade')} · {format(evidence.mean,4)} {asset.currency}</p>
            </>}
            <p className="hint">{ci?'95% · '+ci.map(v=>format(v,4)).join(' … ')+' '+asset.currency:t('Requires 30 closes across 10 UTC entry days.')}</p>
            <p className="hint">{t('Same asset, strategy, model and entry regime. Excludes Live Scan and manual trades.')}</p>
          </>:<p className="hint">{t('Unavailable')}</p>}
        </div>
      </div>}
    </div>
  </section>
}
