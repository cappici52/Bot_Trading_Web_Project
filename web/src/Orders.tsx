import { Activity, CircleHelp, ShieldCheck } from 'lucide-react'
import { type Asset, type State, strategies } from './api'
import { useLocale } from './locale'

export function Orders({ asset, state, busy, submit }: {
  asset: Asset; state: State; busy: boolean; submit: (side: 'BUY' | 'SELL') => void
}) {
  const { t, format, status } = useLocale()
  const account = state.accounts.find(row => row.currency === asset.currency)
  const position = state.positions.find(row => row.symbol === asset.symbol)
  const config = state.settings
  const signal = asset.signal
  const blocked = asset.price === null || state.halted || !state.execution_enabled || busy || !!asset.pending
  return <aside className="panel trade-panel">
    <div className="panel-heading"><Activity size={17} /><h2>{t('Paper order')}</h2></div>
    <div className="panel-pad">
      <div className="data-line"><span>{t('Available cash')}</span><strong>{format(account?.cash)} {account?.currency}</strong></div>
      <div className="data-line"><span>{t('Order allocation')}</span><strong>{t('{value}% of equity', { value: config.allocation_pct })}</strong></div>
      <div className="data-line"><span>{t('Simulated fee')}</span><strong>{config.fee_bps} bps</strong></div>
      <div className="grid grid-cols-2 gap-2 pt-4">
        <button className="button button-buy" disabled={blocked || !!position || !!account?.risk_halted} onClick={() => submit('BUY')}>{t('Buy')}</button>
        <button className="button button-sell" disabled={blocked || !position} onClick={() => submit('SELL')}>{t('Sell')}</button>
      </div>
      <p className="hint mt-3" aria-live="polite">{asset.pending ? t('{side} queued. Waiting for a fresh trade.', { side: t(asset.pending.side) }) :
        state.halted ? t('Emergency stop is active.') : !state.execution_enabled ? t('Paper execution is paused.') :
        asset.price === null ? status(asset.status) :
        t(account?.risk_halted ? 'Account drawdown limit reached.' : 'Orders settle in your local simulated portfolio.')}</p>
    </div>
    <div className="panel-heading border-top"><ShieldCheck size={17} /><h2>{t('Strategy signal')}</h2></div>
    <div className="panel-pad">
      <div className="signal-title"><strong>{t(strategies[config.strategy])}</strong><span className={`tag ${signal?.action === 'BUY' ? 'tag-live' : ''}`}>{t(signal?.action ?? 'Waiting')}</span></div>
      <div className="data-line"><span>{t('Market regime')}</span><strong>{signal ? t(signal.regime) : '—'}</strong></div>
      <div className="data-line"><span>RSI / ADX</span><strong>{format(signal?.indicators.rsi, 1)} / {format(signal?.indicators.adx, 1)}</strong></div>
      <div className="data-line"><span>EMA 12 / 26</span><strong>{format(signal?.indicators.ema_fast)} / {format(signal?.indicators.ema_slow)}</strong></div>
      <div className="data-line"><span>MACD / ATR</span><strong>{format(signal?.indicators.macd)} / {format(signal?.indicators.atr)}</strong></div>
      <p className="hint mt-4 flex items-start gap-2"><CircleHelp size={15} className="shrink-0" />{t('Signals use closed one-minute candles.')}</p>
    </div>
  </aside>
}
