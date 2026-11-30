import { Activity, CircleHelp, ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import { type Asset, type State, strategies } from './api'
import { useLocale } from './locale'

export function Orders({ asset, state, busy, submit, cancel }: {
  asset: Asset; state: State; busy: boolean
  submit: (side: 'BUY' | 'SELL', kind: 'MARKET' | 'LIMIT', limit: string | null) => void
  cancel: (id: number) => void
}) {
  const { t, format, status } = useLocale()
  const [kind, setKind] = useState<'MARKET' | 'LIMIT'>('MARKET')
  const [limit, setLimit] = useState('')
  const account = state.accounts.find(row => row.currency === asset.currency)
  const position = state.positions.find(row => row.symbol === asset.symbol)
  const config = state.settings
  const signal = asset.signal
  const blocked = asset.price === null || state.halted || !state.execution_enabled || busy || !!asset.pending ||
    (kind === 'LIMIT' && (!Number.isFinite(Number(limit)) || Number(limit) <= 0))
  const submitSide = (side: 'BUY' | 'SELL') => submit(side, kind, kind === 'LIMIT' ? limit : null)
  return <aside className="panel trade-panel">
    <div className="panel-heading"><Activity size={17} /><h2>{t('Paper order')}</h2></div>
    <div className="panel-pad">
      <div className="data-line"><span>{t('Available cash')}</span><strong>{format(account?.available ?? account?.cash)} {account?.currency}</strong></div>
      <div className="data-line"><span>{t('Order allocation')}</span><strong>{t('{value}% of equity', { value: config.allocation_pct })}</strong></div>
      <div className="data-line"><span>{t('Simulated fee')}</span><strong>{config.fee_bps} bps</strong></div>
      <div className="segmented mt-3" role="group" aria-label={t('Order type')}>
        {(['MARKET', 'LIMIT'] as const).map(option => <button key={option} aria-pressed={kind === option}
          className={kind === option ? 'selected' : ''} onClick={() => setKind(option)}>{t(option)}</button>)}
      </div>
      {kind === 'LIMIT' && <label className="field mt-2">{t('Limit price')}
        <input type="number" min="0" step="any" value={limit} onChange={event => setLimit(event.target.value)} />
      </label>}
      <div className="grid grid-cols-2 gap-2 pt-3">
        <button className="button button-buy" disabled={blocked || state.bot_mode !== 'RUNNING' || !!position || !!account?.risk_halted} onClick={() => submitSide('BUY')}>{t('Buy')}</button>
        <button className="button button-sell" disabled={blocked || !position} onClick={() => submitSide('SELL')}>{t('Sell')}</button>
      </div>
      {asset.pending?.id != null && <button className="button outline mt-2" disabled={busy}
        onClick={() => cancel(asset.pending!.id!)}>{t('Cancel order')}</button>}
      <p className="hint mt-3" aria-live="polite">{asset.pending ? t('{side} queued. Waiting for an eligible quote.', { side: t(asset.pending.side) }) :
        state.halted ? t('Emergency stop is active.') : !state.execution_enabled ? t('Paper execution is paused.') :
        asset.price === null ? status(asset.status) :
        t(account?.risk_halted ? 'Account drawdown limit reached.' : state.bot_mode !== 'RUNNING' ? 'Paper bot is paused or stopped.' :
          'Orders settle in your local simulated portfolio.')}</p>
    </div>
    <div className="panel-heading border-top"><ShieldCheck size={17} /><h2>{t('Strategy signal')}</h2></div>
    <div className="panel-pad">
      <div className="signal-title"><strong>{t(strategies[config.strategy])}</strong><span className={`tag ${signal?.action === 'BUY' ? 'tag-live' : ''}`}>{t(signal?.action ?? 'Waiting')}</span></div>
      <div className="data-line"><span>{t('Market regime')}</span><strong>{signal ? t(signal.regime) : '—'}</strong></div>
      <div className="data-line"><span>RSI / ADX</span><strong>{format(signal?.indicators.rsi, 1)} / {format(signal?.indicators.adx, 1)}</strong></div>
      <div className="data-line"><span>EMA 20 / 50 / 200</span><strong>{format(signal?.indicators.ema_20)} / {format(signal?.indicators.ema_50)} / {format(signal?.indicators.ema_200)}</strong></div>
      <div className="data-line"><span>MACD / ATR</span><strong>{format(signal?.indicators.macd)} / {format(signal?.indicators.atr)}</strong></div>
      {signal?.model_version && <div className="data-line"><span>{t('Model version')}</span><strong>{signal.model_version}</strong></div>}
      {signal?.ml_score != null && <div className="data-line"><span>{t('Model label score')}</span><strong>{format(signal.ml_score, 3)}</strong></div>}
      {signal?.signal_reasons?.map(reason => <p className="hint mt-2" key={reason}>{t(reason)}</p>)}
      <p className="hint mt-4 flex items-start gap-2"><CircleHelp size={15} className="shrink-0" />{t('Signals use completed swing candles ({timeframe}).', { timeframe: signal?.timeframe ?? '1h' })}</p>
    </div>
  </aside>
}
