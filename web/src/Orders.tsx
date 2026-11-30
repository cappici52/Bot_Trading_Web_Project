import { Activity, CircleHelp, ShieldCheck } from 'lucide-react'
import { type Asset, type State, format, strategies } from './api'

export function Orders({ asset, state, busy, submit }: {
  asset: Asset; state: State; busy: boolean; submit: (side: 'BUY' | 'SELL') => void
}) {
  const account = state.accounts.find(row => row.currency === asset.currency)
  const position = state.positions.find(row => row.symbol === asset.symbol)
  const config = state.settings
  const signal = asset.signal
  const blocked = asset.price === null || state.halted || busy || !!asset.pending
  return <aside className="panel trade-panel">
    <div className="panel-heading"><Activity size={17} /><h2>Paper order</h2></div>
    <div className="panel-pad">
      <div className="data-line"><span>Available cash</span><strong>{format(account?.cash)} {account?.currency}</strong></div>
      <div className="data-line"><span>Order allocation</span><strong>{config.allocation_pct}% of equity</strong></div>
      <div className="data-line"><span>Simulated fee</span><strong>{config.fee_bps} bps</strong></div>
      <div className="grid grid-cols-2 gap-2 pt-4">
        <button className="button button-buy" disabled={blocked || !!position || !!account?.risk_halted} onClick={() => submit('BUY')}>Buy</button>
        <button className="button button-sell" disabled={blocked || !position} onClick={() => submit('SELL')}>Sell</button>
      </div>
      <p className="hint mt-3" aria-live="polite">{asset.pending ? `${asset.pending.side} queued. Waiting for a fresh trade.` :
        state.halted ? 'Emergency stop is active.' : asset.price === null ? asset.status :
        account?.risk_halted ? 'Account drawdown limit reached.' : 'Orders settle in your local simulated portfolio.'}</p>
    </div>
    <div className="panel-heading border-top"><ShieldCheck size={17} /><h2>Strategy signal</h2></div>
    <div className="panel-pad">
      <div className="signal-title"><strong>{strategies[config.strategy]}</strong><span className={`tag ${signal?.action === 'BUY' ? 'tag-live' : ''}`}>{signal?.action ?? 'Waiting'}</span></div>
      <div className="data-line"><span>Market regime</span><strong>{signal?.regime ?? '—'}</strong></div>
      <div className="data-line"><span>RSI / ADX</span><strong>{format(signal?.indicators.rsi, 1)} / {format(signal?.indicators.adx, 1)}</strong></div>
      <div className="data-line"><span>EMA 12 / 26</span><strong>{format(signal?.indicators.ema_fast)} / {format(signal?.indicators.ema_slow)}</strong></div>
      <div className="data-line"><span>MACD / ATR</span><strong>{format(signal?.indicators.macd)} / {format(signal?.indicators.atr)}</strong></div>
      <p className="hint mt-4 flex items-start gap-2"><CircleHelp size={15} className="shrink-0" />Signals use closed one-minute candles.</p>
    </div>
  </aside>
}
