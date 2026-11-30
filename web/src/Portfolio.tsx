import { type State, format, timestamp } from './api'

export function AccountCards({ state }: { state: State }) {
  return <div className="account-grid">
    {state.accounts.map(account => <section className="panel account" key={account.currency}>
      <div className="flex items-center justify-between gap-3">
        <span className="hint">{account.currency} equity</span>
        {account.risk_halted ? <span className="tag tag-stop">Drawdown limit</span> : <span className="currency">{account.currency}</span>}
      </div>
      <strong className="account-total">{format(account.equity)}</strong>
      <p className="hint">{format(account.cash)} available cash{account.equity === null ? ' · Unpriced positions' : ''}</p>
    </section>)}
    <section className="panel account">
      <div className="flex items-center justify-between gap-3"><span className="hint">Trading engine</span><span className={`tag ${state.halted ? 'tag-stop' : 'tag-live'}`}>{state.halted ? 'Halted' : 'Online'}</span></div>
      <strong className="account-total">{state.positions.length} <span>open {state.positions.length === 1 ? 'position' : 'positions'}</span></strong>
      <p className="hint">Automatic trading {state.settings.auto_trade ? (state.halted ? 'paused' : 'enabled') : 'disabled'}</p>
    </section>
  </div>
}

export function Positions({ state }: { state: State }) {
  return <section className="panel">
    <div className="panel-heading"><h2>Open positions</h2></div>
    {state.positions.length ? <div className="table-scroll">
      <table><thead><tr><th>Asset</th><th>Quantity</th><th>Entry</th><th>Live mark</th><th>Unrealized P&amp;L</th></tr></thead>
        <tbody>{state.positions.map(position => {
          const currency = state.assets.find(asset => asset.symbol === position.symbol)?.currency
          return <tr key={position.symbol}><td><strong>{position.symbol}</strong></td><td>{format(position.quantity, 6)}</td>
            <td>{format(position.entry)} {currency}</td><td>{format(position.mark)}</td>
            <td className={(position.unrealized ?? 0) < 0 ? 'negative' : 'positive'}>{format(position.unrealized)} {currency}</td></tr>
        })}</tbody>
      </table>
    </div> : <p className="empty">No open positions.</p>}
  </section>
}

export function Fills({ state }: { state: State }) {
  return <section className="panel">
    <div className="panel-heading"><h2>Fill history</h2></div>
    {state.fills.length ? <div className="table-scroll">
      <table><thead><tr><th>Time</th><th>Asset</th><th>Side</th><th>Quantity</th><th>Fill price</th><th>Fees</th><th>Spread + slip</th><th>Realized P&amp;L</th><th>Reason</th></tr></thead>
        <tbody>{state.fills.map(fill => {
          const currency = state.assets.find(asset => asset.symbol === fill.symbol)?.currency
          return <tr key={fill.id}><td>{timestamp(fill.time)}</td><td><strong>{fill.symbol}</strong></td>
            <td className={fill.side === 'BUY' ? 'positive' : 'negative'}>{fill.side}</td><td>{format(fill.quantity, 6)}</td>
            <td>{format(fill.price)} {currency}</td><td>{format(fill.fee)}</td><td>{format(fill.friction)}</td>
            <td>{format(fill.pnl)}</td><td>{fill.reason}</td></tr>
        })}</tbody>
      </table>
    </div> : <p className="empty">No fills yet. Filled orders will appear here.</p>}
  </section>
}
