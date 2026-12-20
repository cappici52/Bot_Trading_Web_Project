import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'

const labels = { original: 'Original rules', candidate: 'Trial rules', higher_costs: 'Higher costs' }
type Role = keyof typeof labels
type Arm = {
  closed_trades: number
  interrupted_trades: number
  net_return_pct: number | null
  max_drawdown_pct: number | null
  expectancy: number | null
  risk_halted: boolean
  costs: { fees: number; spread: number; slippage: number }
  average_fill_delay_ms: number | null
  positions: { symbol: string; quantity: number; entry: number }[]
  latest_close: { symbol: string; at: number; net: number; reason: string; crossed_gap: boolean } | null
}
type Study = {
  status: 'ready'
  as_of: number
  checked_at: string
  ttl_ms: number
  feed: string
  alive: boolean
  paused: boolean
  fresh_quotes: boolean
  quotes: Record<string, { fresh: boolean; received_at: number | null }>
  gap_count: number
  last_gap: [number, number] | null
  target: number
  signals_recorded: number
  arms: Record<Role, Arm>
  decision_checkpoint: unknown
  eligible_for_further_research: boolean
}
type Result = Study | { status: 'not_started' | 'failed' }

export function useStudy(active: boolean) {
  const [data, setData] = useState<Result>()
  useEffect(() => {
    const controller = new AbortController()
    let timer: number
    async function poll() {
      try {
        const result = await api<Result>('/strategy-forward', {
          signal: AbortSignal.any([controller.signal, AbortSignal.timeout(4000)]),
        })
        if (!controller.signal.aborted) setData(result)
      } catch {
        if (!controller.signal.aborted) setData({ status: 'failed' })
      }
      if (!controller.signal.aborted) timer = window.setTimeout(poll, active ? 2000 : 15000)
    }
    void poll()
    return () => { controller.abort(); window.clearTimeout(timer) }
  }, [active])
  return data
}

export function studyWarning(data?: Result) {
  if (data?.status === 'failed') return 'Shadow study unavailable'
  if (data?.status !== 'ready') return ''
  if (data.paused) return 'Shadow study paused'
  if (data.feed === 'Provider access unavailable') return data.feed
  if (!data.alive || data.feed === 'Stopped') return 'No recent collector heartbeat'
  if (!data.fresh_quotes) return 'Waiting for fresh quotes'
  return ''
}

export function ForwardStudy({ data }: { data?: Result }) {
  const { t, format, timestamp } = useLocale()
  const [now, setNow] = useState(Date.now)
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(timer)
  }, [])
  if (!data) return <p role="status">{t('Reading study…')}</p>
  if (data.status !== 'ready') return <p className="panel panel-pad" role="status">
    {t(data.status === 'failed' ? 'Shadow study unavailable' : 'No shadow study yet')}
  </p>
  const trial = data.arms.candidate
  const close = trial.latest_close
  const checked = Date.parse(data.checked_at)
  const recent = (time: number) => Math.max(now, data.as_of) - time <= data.ttl_ms
  const fresh = (quote: Study['quotes'][string]) => data.alive && quote.fresh && !!quote.received_at && recent(quote.received_at)
  const warning = studyWarning(data) || (!recent(checked + 999) ? 'No recent collector heartbeat'
    : !Object.values(data.quotes).every(fresh) ? 'Waiting for fresh quotes' : '')
  const percent = (value: number | null) => value == null ? '—' : format(value) + '%'
  return <>
    <section className="panel panel-pad study-summary">
      <div>
        <h2 className={warning ? 'negative' : 'positive'} role="status">Binance · {t(warning || 'Connected')}</h2>
        <p className="hint">{t('Last heartbeat')} · {timestamp(checked)}</p>
        {warning && data.alive && <p className="hint">{t(data.feed)}</p>}
      </div>
      <div>
        <h2>{t('Closed trial trades')} · {trial.closed_trades} / {data.target}</h2>
        <progress aria-label={t('Closed trial trades')} max={data.target} value={trial.closed_trades} />
        <p className="hint">{t('Signals recorded')} · {data.signals_recorded} · {t(!data.decision_checkpoint
          ? 'Collecting evidence' : data.eligible_for_further_research ? 'Review for research' : 'Checkpoint failed')}</p>
      </div>
    </section>
    {data.last_gap && <section className="study-gap">
      <strong>{t('Heartbeat gaps')} · {data.gap_count}</strong> · {timestamp(data.last_gap[0])} → {timestamp(data.last_gap[1])}
      <p>{t('Trial trades across gaps')  } · {trial.interrupted_trades}. {t('Totals include these trades. Stops cannot run while offline.')}</p>
    </section>}
    <section className="panel">
      <h2 className="panel-pad">{t('Last quote received')}</h2>
      <div className="study-quotes">{Object.entries(data.quotes).map(([symbol, q]) =>
        <div key={symbol}><strong>{symbol}</strong> · <span className={fresh(q) ? 'positive' : 'negative'}>
          {t(fresh(q) ? 'Fresh' : 'Unavailable')}</span><p className="hint">{q.received_at ? timestamp(q.received_at) : '—'}</p></div>)}</div>
    </section>
    <section className="panel">
      <h2 className="panel-pad">{t('Simulated accounts')} · USDT</h2>
      <div className="table-scroll" tabIndex={0}><table>
        <thead><tr>{['Rule set', 'Net return', 'Peak drawdown', 'Completed trades', 'Net per trade', 'Fees', 'Spread + slip', 'Mean delay (ms)']
          .map(label => <th key={label}>{t(label)}</th>)}</tr></thead>
        <tbody>{(Object.keys(labels) as Role[]).map(role => {
          const arm = data.arms[role]
          const net = warning ? null : arm.net_return_pct
          return <tr key={role}><th scope="row">{t(labels[role])}{arm.risk_halted && <span className="negative"> · {t('HALTED')}</span>}</th>
            <td className={!net ? '' : net > 0 ? 'positive' : 'negative'}>{percent(net)}</td>
            <td>{percent(arm.max_drawdown_pct)}</td><td>{arm.closed_trades}</td><td>{format(arm.expectancy)}</td>
            <td>{format(arm.costs.fees)}</td><td>{format(arm.costs.spread + arm.costs.slippage)}</td>
            <td>{format(arm.average_fill_delay_ms, 0)}</td></tr>
        })}</tbody>
      </table></div>
    </section>
    <section className="panel panel-pad study-summary">
      <div><h2>{t('Trial positions')}</h2>
        {trial.positions.length ? trial.positions.map(p => <p key={p.symbol}>{p.symbol} · {format(p.quantity, 8)} @ {format(p.entry)} USDT</p>)
          : <p className="hint">{t('No trial positions')}</p>}</div>
      <div><h2>{t('Last trial exit')}</h2>
        {close ? <><p>{close.symbol} · {t(close.reason)} · <strong className={close.net < 0 ? 'negative' : 'positive'}>{format(close.net)} USDT</strong></p>
          <p className="hint">{timestamp(close.at)}{close.crossed_gap && ' · ' + t('Crossed a gap')}</p></> : '—'}</div>
    </section>
    <p className="hint">{t('Independent simulation. The main emergency stop only controls the main account.')}</p>
  </>
}
