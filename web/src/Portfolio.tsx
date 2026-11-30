import { type State, strategies } from './api'
import { useLocale } from './locale'

export function AccountCards({ state }: { state: State }) {
  const { t, format } = useLocale()
  return <div className="account-grid">
    {state.accounts.map(account => <section className="panel account" key={account.currency}>
      <div className="flex items-center justify-between gap-3">
        <span className="hint">{t('{currency} equity', { currency: account.currency })}</span>
        {account.risk_halted ? <span className="tag tag-stop">{t('Drawdown limit')}</span> : <span className="currency">{account.currency}</span>}
      </div>
      <strong className="account-total">{format(account.equity)}</strong>
      <p className="hint">{t('{cash} available cash', { cash: format(account.cash) })}{account.equity === null && <> · {t('Unpriced positions')}</>}</p>
    </section>)}
    <section className="panel account">
      <div className="flex items-center justify-between gap-3"><span className="hint">{t('Trading engine')}</span><span className={`tag ${state.halted ? 'tag-stop' : 'tag-live'}`}>{t(state.halted ? 'Halted' : 'Online')}</span></div>
      <strong className="account-total">{format(state.positions.length, 0)} <span>{t(state.positions.length === 1 ? 'open position' : 'open positions')}</span></strong>
      <p className="hint">{t(!state.settings.auto_trade ? 'Automatic trading disabled' :
        state.halted ? 'Automatic trading paused' : 'Automatic trading enabled')}</p>
    </section>
  </div>
}

export function Positions({ state }: { state: State }) {
  const { t, format } = useLocale()
  return <section className="panel">
    <div className="panel-heading"><h2>{t('Open positions')}</h2></div>
    {state.positions.length ? <div className="table-scroll">
      <table><thead><tr>{['Asset', 'Quantity', 'Entry', 'Live mark', 'Unrealized P&L'].map(label => <th key={label}>{t(label)}</th>)}</tr></thead>
        <tbody>{state.positions.map(position => {
          const currency = state.assets.find(asset => asset.symbol === position.symbol)?.currency
          return <tr key={position.symbol}><td><strong>{position.symbol}</strong></td><td>{format(position.quantity, 6)}</td>
            <td>{format(position.entry)} {currency}</td><td>{format(position.mark)}</td>
            <td className={(position.unrealized ?? 0) < 0 ? 'negative' : 'positive'}>{format(position.unrealized)} {currency}</td></tr>
        })}</tbody>
      </table>
    </div> : <p className="empty">{t('No open positions.')}</p>}
  </section>
}

export function Fills({ state }: { state: State }) {
  const { t, format, timestamp } = useLocale()
  return <section className="panel">
    <div className="panel-heading"><h2>{t('Fill history')}</h2></div>
    {state.fills.length ? <div className="table-scroll">
      <table><thead><tr>{['Time', 'Asset', 'Side', 'Quantity', 'Fill price', 'Fees', 'Spread + slip', 'Realized P&L', 'Reason'].map(label => <th key={label}>{t(label)}</th>)}</tr></thead>
        <tbody>{state.fills.map(fill => {
          const currency = state.assets.find(asset => asset.symbol === fill.symbol)?.currency
          return <tr key={fill.id}><td>{timestamp(fill.time)}</td><td><strong>{fill.symbol}</strong></td>
            <td className={fill.side === 'BUY' ? 'positive' : 'negative'}>{t(fill.side)}</td><td>{format(fill.quantity, 6)}</td>
            <td>{format(fill.price)} {currency}</td><td>{format(fill.fee)}</td><td>{format(fill.friction)}</td>
            <td>{format(fill.pnl)}</td><td>{t(strategies[fill.reason] ?? fill.reason)}</td></tr>
        })}</tbody>
      </table>
    </div> : <p className="empty">{t('No fills yet. Filled orders will appear here.')}</p>}
  </section>
}

export function OrderHistory({ state }: { state: State }) {
  const { t, format, timestamp } = useLocale()
  const orders = state.orders ?? []
  return <section className="panel">
    <div className="panel-heading"><h2>{t('Paper order history')}</h2></div>
    {orders.length ? <div className="table-scroll">
      <table><thead><tr>{['Time', 'Asset', 'Side', 'Order type', 'Quantity', 'Remaining', 'Limit price', 'Status', 'Reason']
        .map(label => <th scope="col" key={label}>{t(label)}</th>)}</tr></thead>
        <tbody>{orders.map(order => <tr key={order.id}>
          <td>{timestamp(order.created_at)}</td><td>{order.symbol}</td><td>{t(order.side)}</td><td>{t(order.kind)}</td>
          <td>{format(order.quantity, 8)}</td><td>{format(order.remaining, 8)}</td><td>{format(order.limit_price, 8)}</td>
          <td>{t(order.status)}</td><td>{order.terminal_reason ? t(order.terminal_reason) : '—'}</td>
        </tr>)}</tbody>
      </table>
    </div> : <p className="empty">{t('No paper orders yet.')}</p>}
  </section>
}
