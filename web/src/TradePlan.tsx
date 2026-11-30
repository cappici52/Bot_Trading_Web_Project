import { ListChecks } from 'lucide-react'
import { useEffect, useState } from 'react'
import { type Asset, type TradePlan as Plan } from './api'
import { useLocale } from './locale'

export function TradePlan({ asset, offline, mode }: { asset: Asset; offline: boolean; mode?: string }) {
  const { t, format, timestamp } = useLocale()
  const plan = asset.trade_plan
  const [expired, setExpired] = useState<Plan>()
  useEffect(() => {
    if (!plan || plan.action === 'WAIT') return
    const timer = window.setTimeout(() => setExpired(plan), plan.valid_for_ms)
    return () => window.clearTimeout(timer)
  }, [plan])

  const current = !offline && plan && plan !== expired && plan.action !== 'WAIT' &&
    plan.valid_for_ms > 0 ? plan : null
  const message = offline ? 'Live connection interrupted. Reconnecting…' :
    plan?.action === 'WAIT' ? plan.reason : 'Waiting for a fresh trade plan.'
  const price = (value: number) => `${format(value, current?.price_digits)} ${asset.currency}`
  return <section className="panel" aria-labelledby="trade-plan-title">
    <div className="panel-heading"><ListChecks size={17} aria-hidden="true" />
      <h2 id="trade-plan-title">{t('Paper trade plan')}</h2>
      <span className={`tag ms-auto ${current?.action === 'BUY' ? 'tag-live' : ''}`}>{t(current?.action ?? 'WAIT')}</span>
    </div>
    <div className="panel-pad">
      <p className="hint">{t(current?.reason ?? message)}</p>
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
        </dl>
        <p className="hint">{t('Quote at {time}. Estimated prices may change before a simulated fill.', { time: timestamp(current.quote_time) })}</p>
        {current.action === 'BUY' && mode !== 'RUNNING' && <p className="hint mt-2">{t('Start the paper bot to allow new entries.')}</p>}
        {current.action !== 'BUY' && mode === 'STOPPED' && <p className="hint mt-2">{t('Protective exits are paused while the bot is stopped.')}</p>}
      </>}
    </div>
  </section>
}
